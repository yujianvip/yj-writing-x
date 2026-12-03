"""把审稿正文转换为本地交付格式，并从实际文件回读验收。"""
import html
import json
import re
from html.parser import HTMLParser
from pathlib import Path

RICH = {'zhihu', 'dayuhao', 'wechat-mp'}
MARKDOWN_LOCAL = {'netease', 'penguin', 'csdn', 'jianshu'}


def inline(text, platform_id=None):
    escaped = html.escape(text)
    opening = '<strong style="font-weight:700">' if platform_id == 'wechat-mp' else '<strong>'
    return re.sub(r'\*\*(.+?)\*\*', lambda match: opening + match.group(1) + '</strong>', escaped)


def render_article(body, images, platform_id):
    blocks = body.split('\n\n')
    parts = []
    wechat = platform_id == 'wechat-mp'
    h2 = '<h2 style="font-size:21px;line-height:1.4;font-weight:700">' if wechat else '<h2>'
    paragraph = '<p style="font-size:16px;line-height:1.8">' if wechat else '<p>'
    list_item = '<li style="font-size:16px;line-height:1.8">' if wechat else '<li>'
    for number, block in enumerate(blocks, 1):
        lines = block.splitlines()
        if len(lines) == 1 and lines[0].startswith('## '):
            parts.append(h2 + inline(lines[0][3:], platform_id) + '</h2>')
        elif lines and all(line.startswith('- ') for line in lines):
            parts.append('<ul>' + ''.join(list_item + inline(line[2:], platform_id) + '</li>' for line in lines) + '</ul>')
        else:
            parts.append(paragraph + '<br>'.join(inline(line, platform_id) for line in lines) + '</p>')
        for image in images:
            if image.get('after_paragraph') == number:
                parts.append(paragraph + '<img src="' + html.escape(image['local_path'], quote=True) +
                             '" alt="' + html.escape(image.get('alt', ''), quote=True) + '"></p>')
    style = ('<style>body{font-family:Arial,"Microsoft YaHei",sans-serif;'
             'font-size:16px;line-height:1.8;color:#242e2a;max-width:760px;margin:auto;padding:24px}'
             'h2{font-size:21px;line-height:1.4;margin:1.5em 0 .6em}'
             'p,ul{margin:0 0 1em}strong{font-weight:700}img{max-width:100%;height:auto}</style>'
             if platform_id == 'wechat-mp' else '')
    return '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">' + style + '</head><body>' + ''.join(parts) + '</body></html>'


class Structure(HTMLParser):
    def __init__(self):
        super().__init__()
        self.headings = self.bold = self.images = self.paragraphs = self.lists = 0
        self.sources = []
        self.styles = {'h2': [], 'p': [], 'strong': [], 'li': []}

    def handle_starttag(self, tag, attrs):
        if tag in self.styles:self.styles[tag].append(dict(attrs).get('style',''))
        if tag == 'h2': self.headings += 1
        elif tag == 'strong': self.bold += 1
        elif tag == 'p': self.paragraphs += 1
        elif tag == 'li': self.lists += 1
        elif tag == 'img':
            self.images += 1
            self.sources.append(dict(attrs).get('src', ''))


def inspect_export(path, platform_id, body, images):
    path = Path(path)
    actual = path.read_text(encoding='utf-8')
    issues = []
    expected_blocks = len(body.split('\n\n'))
    report = {'platform_id': platform_id, 'file': path.name, 'format': path.suffix.lstrip('.'),
              'source_blocks': expected_blocks, 'images_expected': len(images)}
    profiles = json.loads((Path(__file__).resolve().parent.parent/'references/typography-profiles.json').read_text(encoding='utf-8'))['platforms']
    report['typography'] = profiles[platform_id]
    report['platform_render_status'] = 'unverified'
    if path.suffix == '.html':
        parser = Structure()
        parser.feed(actual)
        report.update({'h2': parser.headings, 'strong': parser.bold, 'paragraphs': parser.paragraphs,
                       'list_items': parser.lists, 'images_actual': parser.images})
        if parser.images != len(images): issues.append('实际 HTML 图片数量与清单不一致')
        if parser.sources != [im['local_path'] for im in images]:
            issues.append('实际 HTML 图片顺序或路径与清单不一致')
        if parser.headings != sum(1 for b in body.split('\n\n') if b.startswith('## ') and '\n' not in b):
            issues.append('实际 HTML 二级标题数量不一致')
        if parser.bold != sum(len(re.findall(r'\*\*(.+?)\*\*', b)) for b in body.split('\n\n')):
            issues.append('实际 HTML 加粗数量不一致')
        if platform_id == 'wechat-mp':
            if any('font-size:21px' not in style or 'font-weight:700' not in style for style in parser.styles['h2']):
                issues.append('公众号本地 HTML 二级标题字号或字重丢失')
            if any('font-size:16px' not in style for style in parser.styles['p'] + parser.styles['li']):
                issues.append('公众号本地 HTML 正文字号丢失')
            if any('font-weight:700' not in style for style in parser.styles['strong']):
                issues.append('公众号本地 HTML 局部加粗丢失')
    else:
        report['paragraphs_actual'] = len(actual.split('\n\n'))
        if actual != body: issues.append('实际正文文件与审稿正文不一致')
        if path.suffix == '.txt' and re.search(r'(?m)^## |\*\*[^*]+\*\*', actual):
            issues.append('纯文本交付仍含 Markdown 标记，字号或加粗不会自动生效')
    report['issues'] = issues
    report['ok'] = not issues
    return report


def write_report(folder, report):
    path = Path(folder) / '排版验收.json'
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return path

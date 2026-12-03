"""离线审稿与 SAU/Postiz 交接编译器。所有命令默认仅写本地文件。"""
import argparse
import base64
import copy
import hashlib
import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote
from layout_export import MARKDOWN_LOCAL, RICH, inspect_export, render_article, write_report
from validate_delivery import validate as validate_visual_manifest

PLATFORMS = {'zhihu':'知乎','weibo':'微博','x':'X','xiaohongshu':'小红书','wechat-mp':'微信公众号','baijiahao':'百家号','toutiao':'今日头条','dayuhao':'大鱼号','netease':'网易号','penguin':'企鹅号','csdn':'CSDN','jianshu':'简书','facebook-profile':'Facebook 个人主页','facebook-page':'Facebook Page','reddit':'Reddit'}
MANUAL = {'weibo','wechat-mp','csdn','netease','penguin','jianshu','x','reddit'}
SAU = {'zhihu':('zhihu','upload-article'), 'xiaohongshu':('xiaohongshu','upload-note'), 'dayuhao':('dayu','upload-article'), 'facebook-profile':('facebook','upload-note'), 'facebook-page':('facebook-page','upload-note'), 'baijiahao':('baijiahao','upload-article'), 'toutiao':('toutiao','upload-article')}
SCRIPT_DIR = Path(__file__).resolve().parent


def read(path): return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def write(path, data):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def digest(data): return hashlib.sha256(data).hexdigest()
def stamp(): return datetime.now(timezone.utc).isoformat()
def slug(value):
    if not isinstance(value,str) or not re.fullmatch(r'[a-z0-9-]+',value): raise ValueError('非法标识：'+str(value))
    return value


def validate_content_quality(data):
    """在终稿/导出前检查写作约定，防止结构完整但稿件明显不完整。"""
    profiles=read(SCRIPT_DIR.parent/'references/writing-profiles.json')['platforms']
    platforms=data.get('platforms')
    if not isinstance(platforms,list) or not platforms:
        return ['内容包缺少非空 platforms 数组']
    errors=[];seen=set();normalized_bodies={}
    source_rows=data.get('sources',[])
    source_ids={row.get('id') for row in source_rows if isinstance(row,dict) and isinstance(row.get('id'),str)}
    for p in platforms:
        pid=p.get('platform_id')
        if pid not in PLATFORMS or pid not in profiles:
            errors.append(f'{pid or "未知平台"}: platform_id 未注册');continue
        if pid in seen:errors.append(f'{pid}: 同一平台只能有一条最终稿');continue
        seen.add(pid);profile=profiles[pid]
        title=p.get('title') if isinstance(p.get('title'),str) else ''
        body=p.get('body') if isinstance(p.get('body'),str) else ''
        alts=p.get('alternate_titles')
        if p.get('display_name') and p['display_name']!=PLATFORMS[pid]:
            errors.append(f'{pid}: display_name 应为“{PLATFORMS[pid]}”，当前值疑似错放标题或正文')
        if not title.strip():errors.append(f'{pid}: 缺少推荐标题')
        if not isinstance(alts,list) or len(alts)<2 or any(not isinstance(a,str) or not a.strip() for a in alts):
            errors.append(f'{pid}: 必须提供两个非空备选标题')
        elif len(set([title.strip(),*[a.strip() for a in alts]]))<3:
            errors.append(f'{pid}: 推荐标题和两个备选标题必须互不重复')
        expected_format=profile.get('format')
        expected_role=profile.get('title_role')
        if p.get('format')!=expected_format:
            errors.append(f'{pid}: format 应为 {expected_format}，当前为 {p.get("format") or "缺失"}')
        if p.get('title_role')!=expected_role:
            errors.append(f'{pid}: title_role 应为 {expected_role}，当前为 {p.get("title_role") or "缺失"}')
        if not (isinstance(p.get('content_angle'),str) and p['content_angle'].strip()):
            errors.append(f'{pid}: 缺少成稿前确定的 content_angle')
        if not (isinstance(p.get('reader_task'),str) and p['reader_task'].strip()):
            errors.append(f'{pid}: 缺少具体 reader_task')
        fact_ids=p.get('fact_ids')
        if not isinstance(fact_ids,list) or not fact_ids or any(not isinstance(x,str) or not x.strip() for x in fact_ids):
            errors.append(f'{pid}: fact_ids 必须引用事实底稿中的至少一个事实 ID')
        if not (isinstance(p.get('image_plan'),str) and p['image_plan'].strip()):
            errors.append(f'{pid}: 缺少图片用途或不需要图片的具体理由')
        if not (isinstance(p.get('language'),str) and p['language'].strip()):
            errors.append(f'{pid}: 缺少 language')
        if p.get('status') not in ('draft','needs_verification'):
            errors.append(f'{pid}: status 必须为 draft 或 needs_verification')
        source_refs=p.get('source_ids')
        if not isinstance(source_refs,list) or not source_refs or any(ref not in source_ids for ref in source_refs):
            errors.append(f'{pid}: source_ids 必须引用内容包 sources 中已登记的来源 ID')
        if not isinstance(p.get('posts'),list):
            errors.append(f'{pid}: posts 必须是数组，非串文使用 []')
        if expected_role=='opening' and title and not body.lstrip().startswith(title):
            errors.append(f'{pid}: title_role 为 opening，正文首句必须与 title 完全一致')
        if p.get('format')=='thread':
            posts=p.get('posts')
            if not isinstance(posts,list) or not posts or not all(isinstance(x,str) and x.strip() for x in posts):
                errors.append(f'{pid}: 串文缺少有效 posts')
            text=''.join(posts) if isinstance(posts,list) else ''
        else:
            if not body.strip():errors.append(f'{pid}: 正文不能为空')
            text=body
        normalized = re.sub(r'\s+', '', text)
        previous = normalized_bodies.get(normalized) if normalized else None
        if previous:
            errors.append(f'{pid}: 正文与 {previous} 完全相同；请按平台读者任务和结构重新成稿')
        elif normalized:
            normalized_bodies[normalized] = pid
        tags=p.get('tags',[])
        if not isinstance(tags,list) or any(not isinstance(t,str) or not t.strip() for t in tags):
            errors.append(f'{pid}: tags 必须是非空字符串数组，未使用标签时用 []')
        minimum=profile.get('body_editor_min_chars',0)
        visible_length=len(re.sub(r'\s+','',text))
        exception=p.get('length_exception')
        if minimum and visible_length<minimum and not (isinstance(exception,str) and len(exception.strip())>=20):
            errors.append(f'{pid}: 正文约 {visible_length} 字符，低于本项目编辑目标 {minimum}；如事实材料确实不足，填写至少 20 字的 length_exception 说明，不得用空话补长')
    return errors


def delivery_settings(platform, platform_id):
    settings = dict(platform.get('delivery') or {})
    if platform_id == 'baijiahao' and settings.get('commercial_relationship') is None:
        declarations = (platform.get('upload') or {}).get('declarations') or {}
        recorded = declarations.get('commercial_relationship')
        settings['commercial_relationship'] = recorded if isinstance(recorded, bool) else False
    return settings


def import_bundle(source):
    source=Path(source).resolve();data=read(source)
    if data.get('review_schema')=='yj-review-1':
        for platform in data['platforms']:
            if slug(platform['platform_id']) == 'baijiahao':
                platform['delivery'] = delivery_settings(platform, 'baijiahao')
        return data
    root=source.parent; result={'review_schema':'yj-review-1','topic':data.get('topic','未命名内容'),'sources':data.get('sources',[]),'created_at':stamp(),'platforms':[]}
    for original in data.get('platforms',[]):
        p=copy.deepcopy(original);pid=slug(p['platform_id'])
        if pid not in PLATFORMS: raise ValueError('未注册平台：'+pid)
        if any(r['platform_id']==pid for r in result['platforms']):raise ValueError('请先为同一平台选定一个版本，不同时导入单帖与串文备选')
        p['display_name']=PLATFORMS[pid];p['reviewed']=False;p['images']=[]
        upload=p.get('upload',{});postiz=upload.get('postiz',{})
        p['delivery']={'sau_available':True,'sau_account':upload.get('account_name') or '', 'page':upload.get('page_name') or '', 'integration_id':postiz.get('integration_id') or '', 'subreddit':postiz.get('subreddit') if isinstance(postiz.get('subreddit'),str) else '', 'reddit_type':'', 'source':'', 'commercial_relationship':None,'made_with_ai':True,'preflight_confirmed':False,'reddit_rules_confirmed':False,'is_flair_required':None,'flair':None}
        p['delivery'] = delivery_settings(p, pid)
        entries=[]
        if p.get('visual_manifest'):
            manifest=(root/p['visual_manifest']).resolve()
            if not manifest.is_relative_to(root):raise ValueError('图片清单越过输出目录')
            entries=read(manifest).get('assets',[])
        elif upload.get('media'):entries=upload['media']
        else:entries=[{'path':path,'role':'attachment'} for path in upload.get('image_paths',[])]
        for i,item in enumerate(entries):
            # 手动编辑器备用素材留在图片清单，不进入当前 SAU/Postiz 上传任务。
            if item.get('publish') is False: continue
            if not item.get('path'): continue
            path=Path(item['path']);path=path if path.is_absolute() else root/path
            path=path.resolve()
            if not path.is_relative_to(root):raise ValueError('请先将图片复制到本次内容目录：'+str(path))
            if path.suffix.lower() not in ('.png','.jpg','.jpeg','.webp'):raise ValueError('审稿图片仅支持 PNG/JPEG/WebP')
            mime={'.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.webp':'image/webp'}[path.suffix.lower()]
            raw=path.read_bytes()
            role=item.get('role')
            if role not in ('cover','inline','lead_inline','attachment','carousel'):
                role='inline' if p.get('format')=='article' else 'attachment'
            p['images'].append({'id':item.get('asset_id',f'{pid}-{i+1}'),'name':path.name,'mime':mime,'data':base64.b64encode(raw).decode(),'sha256':digest(raw),'role':role,'content_type':item.get('content_type','image'),'after_paragraph':item.get('after_paragraph',i+1),'post_index':item.get('post_index',1),'alt':item.get('alt_text',item.get('alt','')),'included':True,'reviewed':item.get('status')=='reviewed' or item.get('reviewed') is True,'ai_generated':item.get('ai_generated',item.get('origin')=='generated')})
            if item.get('feature_id'):
                p['images'][-1]['feature_id']=item['feature_id']
        result['platforms'].append(p)
    if not result['platforms']:raise ValueError('内容包没有平台稿件')
    return result


def make_review(source,destination):
    destination=Path(destination).resolve()
    if destination.exists():raise FileExistsError('审稿页已存在，请换一个文件名避免覆盖修改')
    data=import_bundle(source)
    previous_root=data.pop('review_media_root',None)
    media_root=destination.with_name(destination.stem+'-图片')
    if any(p['images'] for p in data['platforms']):
        media_root.mkdir()
        data['review_media_root']=str(media_root)
    for p in data['platforms']:
        for index,image in enumerate(p['images'],1):
            raw,suffix=decode_image(image,previous_root)
            relative=Path(slug(p['platform_id']))/f'{index:02d}{suffix}'
            target=media_root/relative
            target.parent.mkdir(exist_ok=True)
            target.write_bytes(raw)
            image.pop('data',None)
            image.update(asset_ref=relative.as_posix(),sha256=digest(raw),
                         preview_src=quote(f'{media_root.name}/{relative.as_posix()}'))
    template=(SCRIPT_DIR.parent/'assets/review.html').read_text(encoding='utf-8')
    encoded=base64.b64encode(json.dumps(data,ensure_ascii=False).encode()).decode()
    destination.write_text(template.replace('__REVIEW_DATA__',encoded),encoding='utf-8')
    return destination


def choose_route(pid, settings, has_images):
    if pid in SAU and settings.get('sau_available',True) and (has_images or pid not in ('facebook-page','facebook-profile','xiaohongshu')):return 'sau'
    return None


def media_capacity_issue(pid, route, images):
    profiles=read(SCRIPT_DIR.parent/'references/image-delivery-profiles.json')['platforms']
    limit=profiles.get(pid,{}).get('media_item_limit')
    attachments=sum(image.get('role')=='attachment' for image in images)
    if isinstance(limit,int) and attachments>limit:
        return f'本地已交齐 {attachments} 张独立特点图，超过单帖媒体上限 {limit} 张，待确认发布形式'
    return None


def decode_image(image,media_root=None):
    if 'data' in image:
        raw=base64.b64decode(image['data'],validate=True)
    else:
        if not media_root or not image.get('sha256'):
            raise ValueError('定稿缺少图片目录或校验值')
        root=Path(media_root)
        relative=Path(image['asset_ref'])
        if not root.is_absolute() or relative.anchor or relative.suffix.lower() not in ('.png','.jpg','.jpeg','.webp'):
            raise ValueError('定稿图片路径无效')
        root=root.resolve()
        path=(root/relative).resolve()
        if not path.is_relative_to(root):
            raise ValueError('定稿图片路径越过图片目录')
        raw=path.read_bytes()
    mime=image['mime']
    signatures={'image/png':raw.startswith(b'\x89PNG\r\n\x1a\n'),'image/jpeg':raw.startswith(b'\xff\xd8'),'image/webp':raw.startswith(b'RIFF') and raw[8:12]==b'WEBP'}
    if not signatures.get(mime):raise ValueError('图片数据与类型不匹配')
    if image.get('sha256') and digest(raw)!=image['sha256']:raise ValueError('图片哈希不一致')
    return raw, {'image/png':'.png','image/jpeg':'.jpg','image/webp':'.webp'}[mime]


def compile_platform(p, folder, media_root=None):
    pid=slug(p['platform_id']);settings=delivery_settings(p, pid);issues=[];content_issues=[];warnings=[]
    title=p.get('title','').strip();body=p.get('body','');posts=p.get('posts',[])
    tags=p.get('tags',[]);images=[]
    if p.get('status')=='needs_verification':content_issues.append('事实仍待核验')
    if not title:content_issues.append('标题/开头不能为空')
    if p.get('format')=='thread':
        if not posts or not all(isinstance(x,str) and x.strip() for x in posts):content_issues.append('串文缺少有效条目')
        if body:content_issues.append('串文 body 必须为空，正文存入 posts')
    elif not body.strip():content_issues.append('正文不能为空')
    if not isinstance(tags,list) or any(not isinstance(t,str) or not t.strip() or ',' in t or '\n' in t for t in tags):raise ValueError('标签应为非空字符串数组，不含逗号或换行')
    if len(set(tags))!=len(tags):content_issues.append('标签重复，请去重')
    if p.get('delivery_mode')=='text_and_images' and not any(im.get('included',True) for im in p.get('images',[])):
        content_issues.append('本稿要求实际图片，但图片清单为空')
    if p.get('delivery_mode')=='text_and_images' and p.get('visual_status') not in ('reviewed','complete'):
        content_issues.append('图片交付状态尚未完成')
    for i,image in enumerate(p.get('images',[]),1):
        if not image.get('included',True):continue
        raw,ext=decode_image(image,media_root);name=f'{i:02d}{ext}';dest=folder/'images'/name;dest.parent.mkdir(exist_ok=True,parents=True);dest.write_bytes(raw)
        record={k:v for k,v in image.items() if k not in ('data','asset_ref','preview_src')};record['local_path']=str(dest.resolve());record['sha256']=digest(raw);record['bytes']=len(raw);images.append(record)
        if not image.get('reviewed'):content_issues.append(f'第 {i} 张图片未检查')
        if not isinstance(image.get('ai_generated'),bool):content_issues.append(f'第 {i} 张图片的 AI 生成状态未确认')
        if image.get('mime')=='image/webp':issues.append(f'第 {i} 张图片需转为当前兼容交付约定的 PNG/JPEG')
    if p.get('feature_ids'):
        delivered=[image.get('feature_id') for image in images]
        if len(delivered)!=len(p['feature_ids']) or set(delivered)!=set(p['feature_ids']):
            content_issues.append('每个特点必须对应一张纳入交接的独立图片')
        covers=[image.get('feature_id') for image in images if image.get('content_type')=='cover']
        if covers!=[p.get('cover_feature_id')]:
            content_issues.append('最大特点图必须是唯一封面或首图')
    issues.extend(content_issues)
    route=choose_route(pid,settings,bool(images))
    capacity_issue=media_capacity_issue(pid,route,images)
    if capacity_issue:
        route=None
        issues.append(capacity_issue)
    elif not route:
        issues.append('当前没有可靠的自动网页入口；请从平台创作者后台网页发布')
    if not settings.get('preflight_confirmed'):issues.append('尚未完成账号、声明、素材权利和当前平台限制检查')
    if not isinstance(settings.get('commercial_relationship'),bool):issues.append('请明确是否存在商业合作')
    if p.get('format')=='thread' and pid!='x':issues.append('本适配器仅支持 X 串文')
    final_text=body
    if pid=='x' and tags:
        suffix=' '.join('#'+t.lstrip('#') for t in tags)
        if p.get('format')=='thread':posts=posts[:-1]+[posts[-1]+'\n\n'+suffix]
        else:final_text=body+'\n\n'+suffix
    (folder/'正文.txt').write_text(final_text,encoding='utf-8')
    if posts:
        for i,post in enumerate(posts,1):(folder/f'串文-{i:02d}.txt').write_text(post,encoding='utf-8')
    (folder/'标题.txt').write_text(title,encoding='utf-8')
    (folder/'封面文字.txt').write_text(p.get('cover_text',''),encoding='utf-8')
    task={'task_schema':'yj-upload-1','platform_id':pid,'route':route,'created_at':stamp(),'issues':issues,'warnings':warnings,'files':{},'execution_status':'not_executed'}
    if pid == 'baijiahao':
        task['commercial_relationship'] = settings.get('commercial_relationship')
    if route=='sau':
        account=settings.get('sau_account','').strip()
        if not account:issues.append('未填写 SAU 账号别名')
        args=list(SAU[pid])+['--account',account,'--title',title]
        if pid in ('xiaohongshu','facebook-profile','facebook-page'):
            if not images:issues.append('该 SAU 图文入口需要实际图片')
            args+=['--images']+[m['local_path'] for m in images]
            if pid=='xiaohongshu':
                args+=['--note',body]
                if settings.get('made_with_ai'):args+=['--ai-generated']
                if len(title)>20:issues.append('小红书标题超过当前 SAU 的 20 字符处理范围')
                if len(tags)>10:issues.append('小红书标签超过 SAU 的 10 项限制')
            else:
                if not body.startswith(title):issues.append('Facebook 开头必须与正文开头一致，避免重复标题')
                rest=body[len(title):].lstrip() if body.startswith(title) else body
                args+=['--note',rest]
                final_text=title+('\n\n'+rest if rest else '')+ ('\n\n'+' '.join('#'+x.lstrip('#') for x in tags) if tags else '')
                (folder/'正文.txt').write_text(final_text,encoding='utf-8')
                if pid=='facebook-page':
                    if not settings.get('page'):issues.append('未指定 Facebook Page 发布主体名称')
                    args+=['--page',settings.get('page','')]
            if tags:args+=['--tags',','.join(tags)]
        elif pid in ('zhihu','dayuhao'):
            if p.get('format')!='article':issues.append('SAU 当前映射只支持文章，不支持回答或短帖')
            for m in images:
                if not isinstance(m.get('after_paragraph'),int) or not 1<=m['after_paragraph']<=len(body.split('\n\n')):issues.append('正文图片插入段落编号无效')
            article=folder/'正文.html';article.write_text(render_article(body,images,pid),encoding='utf-8');args+=['--content-file',str(article.resolve())]
            if pid=='zhihu' and len(title)>100:issues.append('知乎标题超过 SAU 的 100 字符限制')
            if tags:warnings.append('该 SAU 文章接口无标签字段，标签仅保留在定稿中，不追加正文')
            if pid=='dayuhao':
                source=settings.get('source','');allowed=('无需标注','AI生成','虚构演绎','营销信息','转载','个人观点','不适宜未成年人')
                if source not in allowed:issues.append('请指定大鱼信息来源枚举')
                args+=['--source',source]
                if settings.get('made_with_ai') and source!='AI生成':
                    issues.append('AI 生成稿必须选择大鱼号「AI生成」信息来源')
                if source=='转载':
                    if not settings.get('source_url','').startswith(('https://','http://')):issues.append('大鱼转载需要来源 URL')
                    args+=['--source-url',settings.get('source_url','')]
                units=sum(1 if ord(c)>127 else .5 for c in title)
                if not 5<=units<=50:issues.append('大鱼标题不满足 SAU 加权 5–50 字')
                if any(m['bytes']>5*1024*1024 for m in images):issues.append('大鱼单图超过当前 SAU 的 5 MiB 限制')
                covers=[i for i,m in enumerate(images,1) if m.get('role')=='cover']
                if covers and len(covers) not in (1,3):issues.append('大鱼封面须为 1 或 3 个正文图片索引')
                if covers:args+=['--cover-indices']+[str(i) for i in covers]
        else:
            covers=[m for m in images if m.get('role')=='cover']
            if any(m.get('role')!='cover' for m in images):issues.append('此 SAU 接口不支持正文插图；请明确排除正文图或等待接口升级，不能静默丢图')
            if len(covers)>1:issues.append('此 SAU 接口只接收一张封面')
            if pid=='baijiahao' and not covers:issues.append('百家号需要封面图片')
            limit={'baijiahao':64,'toutiao':30}[pid]
            if len(title)>limit:issues.append('标题不满足当前 SAU 长度限制')
            args+=['--content-file',str((folder/'正文.txt').resolve())]
            if covers:args+=['--cover',covers[0]['local_path']]
            if covers:
                size_limit={'baijiahao':5,'toutiao':20}[pid]*1024*1024
                if covers[0]['bytes']>size_limit:issues.append('封面超过当前 SAU 的大小处理范围')
            if tags:args+=['--tags',','.join(tags)]
            if pid in ('baijiahao','toutiao') and settings.get('made_with_ai'):
                args+=['--ai-generated']
            args+=['--publish']
        task['argv']=args
    if pid in RICH:
        article=folder/'正文.html'
        if not article.exists():article.write_text(render_article(body,images,pid),encoding='utf-8')
        layout_file=article
    elif pid in MARKDOWN_LOCAL:
        layout_file=folder/'正文.md'
        layout_file.write_text(body,encoding='utf-8')
    else:
        layout_file=folder/'正文.txt'
    layout_report=inspect_export(layout_file,pid,final_text if layout_file.suffix=='.txt' else body,images if layout_file.suffix=='.html' else [])
    write_report(folder,layout_report)
    content_issues.extend(layout_report['issues'])
    issues.extend(layout_report['issues'])
    task['layout_report']='排版验收.json'
    manual_handoff=route is None and (pid in MANUAL or bool(capacity_issue))
    task['handoff_mode']='automatic' if route else ('manual' if manual_handoff else 'unavailable')
    if manual_handoff:
        manual={'schema':'yj-manual-handoff-1','platform_id':pid,'platform_name':PLATFORMS[pid],
                'upload_status':'blocked' if capacity_issue else 'manual_required','title_file':'标题.txt','body_file':layout_file.name,
                'cover_text_file':'封面文字.txt','images':[{'file':Path(m['local_path']).relative_to(folder).as_posix(),
                    'order':i,'role':m.get('role'),'after_paragraph':m.get('after_paragraph'),
                    'alt':m.get('alt','')} for i,m in enumerate(images,1)],
                'checks':['在目标账号编辑器核对标题、正文排版和插图位置','核对当次平台链接、AI 标识、版权及账号规则','发布前逐张检查图片文字与裁切']}
        if capacity_issue:
            manual['upload_block_reason']=capacity_issue
        write(folder/'手动上传清单.json',manual)
        intro=capacity_issue or '当前没有已核验的自动网页图文入口。本目录供登录平台后台后逐项复制。'
        lines=['# '+PLATFORMS[pid]+'手动交接包','',intro,'',
               '1. 标题：`标题.txt`','2. 正文：`'+layout_file.name+'`','3. 封面文字：`封面文字.txt`',
               '4. 图片按 `手动上传清单.json` 中的顺序、用途和段落位置插入；不要把本地 HTML 预览当成平台最终排版。',
               '5. 在目标账号编辑器核对链接、AI 标识、素材权利、标题和图片裁切后再提交。','','图片文件：']
        lines += [f"- {m['order']:02d} `{m['file']}`（{m['role']}；正文段落 {m['after_paragraph']} 后）" for m in manual['images']]
        if not images:lines.append('- 无实际图片；若本稿要求配图，先完成图片再发布。')
        (folder/'手动上传说明.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    task['content_status']='complete' if not content_issues else 'incomplete'
    task['content_issues']=content_issues
    task['upload_status']='ready' if not issues else 'blocked'
    task['upload_issues']=[issue for issue in issues if issue not in content_issues]
    task['ready']=not issues
    for path in folder.rglob('*'):
        if path.is_file():task['files'][str(path.resolve())]=digest(path.read_bytes())
    write(folder/'上传任务.json',task)
    return task


def topic_allocation(data):
    platforms=data['platforms']
    missing={};lines=['# 选题分配','','来源：本次内容包的编辑分配字段；空项不自动猜测。','',
                      '| 平台 | 写作路线 | 读者任务 | 内容角度 | 选用事实 ID | 内容形态/结构 | 图片作用 |','|---|---|---|---|---|---|---|']
    profiles=read(SCRIPT_DIR.parent/'references/writing-profiles.json')['platforms']
    mdcell=lambda value: str(value or '未记录').replace('|','\\|').replace('\n',' ')
    for p in platforms:
        pid=slug(p['platform_id']);angle=(p.get('content_angle') or '').strip();task=(p.get('reader_task') or '').strip()
        mode=profiles[pid]['mode']
        fact_ids=p.get('fact_ids') or []
        if isinstance(fact_ids,str):fact_ids=[fact_ids]
        facts='、'.join(str(x) for x in fact_ids if str(x).strip())
        content_format=(p.get('format') or '').strip()
        image_plan=(p.get('image_plan') or '').strip()
        if not image_plan and p.get('images'):
            image_plan='；'.join(f"{im.get('role','图片')}：{im.get('placement','位置未记录')}" for im in p['images'] if im.get('included',True))
        lines.append(f"| {PLATFORMS[pid]} | {'专用 Skill' if mode=='dedicated' else '共用模板＋平台配置'} | {mdcell(task)} | {mdcell(angle)} | {mdcell(facts)} | {mdcell(content_format)} | {mdcell(image_plan)} |")
        gaps=[]
        if not angle:gaps.append('content_angle')
        if not task:gaps.append('reader_task')
        if not facts:gaps.append('fact_ids')
        if not content_format:gaps.append('format')
        if not image_plan:gaps.append('image_plan 或实际图片位置')
        if gaps:missing[pid]=['选题分配字段缺少：'+', '.join(gaps)]
    lines.append('')
    return '\n'.join(lines),missing


def export_review(source,destination):
    source=Path(source);data=read(source)
    if data.get('review_schema')!='yj-review-1':raise ValueError('请从审稿页保存定稿 JSON 后再导出')
    quality_errors=validate_content_quality(data)
    if quality_errors:raise ValueError('内容质量门槛未通过；请先修正内容包再导出：\n'+'\n'.join(quality_errors))
    data['content_quality_gate']='passed'
    allocation_text,allocation_missing=topic_allocation(data)
    destination=Path(destination).resolve()
    if destination.exists():raise FileExistsError('交接目录已存在；修改后请导出新的版本目录')
    destination.mkdir(parents=True);seen=set();tasks=[]
    for p in data['platforms']:
        pid=slug(p['platform_id'])
        if pid not in PLATFORMS or pid in seen:raise ValueError('未知或重复平台')
        seen.add(pid);folder=destination/pid;folder.mkdir();tasks.append(compile_platform(p,folder,data.get('review_media_root')))
    (destination/'选题分配.md').write_text(allocation_text,encoding='utf-8')
    shutil.copyfile(source,destination/'审稿定稿.json')
    shutil.copyfile(SCRIPT_DIR/'run_upload.py',destination/'run_upload.py')
    source_hash=digest(source.read_bytes())
    report={'created_at':stamp(),'source_sha256':source_hash,'review_sha256':source_hash,'allocation_status':'complete' if not allocation_missing else 'incomplete','platforms':[{'platform_id':t['platform_id'],'route':t['route'],'task_sha256':digest((destination/t['platform_id']/'上传任务.json').read_bytes()),'handoff_mode':t['handoff_mode'],'manual_package':f"{t['platform_id']}/手动上传说明.md" if t['handoff_mode']=='manual' else None,'content_status':t['content_status'],'upload_status':t['upload_status'],'ready':t['ready'],'content_issues':t['content_issues'],'upload_issues':t['upload_issues'],'issues':t['issues'],'warnings':t['warnings']} for t in tasks]}
    write(destination/'交接报告.json',report)
    lines=['# 终稿与上传交接报告','','本次没有执行上传。内容完成与上传就绪分别记录。执行器默认只检查；明确执行才写入平台。仅平台网页发布；SAU 命令可能直接发布，其他平台交付手动网页上传包。','']
    for t in tasks:
        lines+=['## '+PLATFORMS[t['platform_id']],f"内容：{t['content_status']}；上传：{t['upload_status']}；交付方式：{'手动上传包' if t['handoff_mode']=='manual' else (t['route'] or '未接入')}"]
        if t['handoff_mode']=='manual':lines.append(f"- 本地手动上传说明：`{t['platform_id']}/手动上传说明.md`")
        lines+=['- '+x for x in t['issues']+t['warnings']];lines.append('')
    (destination/'交接报告.md').write_text('\n'.join(lines),encoding='utf-8')
    return report


def check_visual_manifests(source, raw):
    """新终稿在落盘前检查图片文件、逐图目视记录和逐平台图片交付契约。"""
    root=source.parent
    image_profiles=read(SCRIPT_DIR.parent/'references/image-delivery-profiles.json')['platforms']
    errors=[]
    for platform in raw.get('platforms',[]):
        pid=platform.get('platform_id','未知平台')
        mode=platform.get('delivery_mode')
        if mode not in ('text_only','text_and_images'):
            errors.append(f'{pid}: 新内容包必须明确 delivery_mode 为 text_only 或 text_and_images')
            continue
        if mode=='text_only':
            upload=platform.get('upload') or {}
            if platform.get('visual_manifest') or platform.get('images') or upload.get('media') or upload.get('image_paths'):
                errors.append(f'{pid}: text_only 不应包含图片清单或上传图片')
            continue
        if platform.get('visual_status') not in ('reviewed','complete'):
            errors.append(f'{pid}: 图文交付 visual_status 尚未完成')
        relative=platform.get('visual_manifest')
        if not isinstance(relative,str) or not relative:
            errors.append(f'{pid}: 图文交付缺少 visual_manifest')
            continue
        manifest=(root/relative).resolve()
        if not manifest.is_relative_to(root):
            errors.append(f'{pid}: 图片清单越过内容目录')
            continue
        try:
            manifest_data=read(manifest)
            if manifest_data.get('platform_id')!=pid:
                errors.append(f'{pid}: 图片清单 platform_id 不匹配')
            visual_errors=validate_visual_manifest(manifest,root,True,True)
            errors.extend(f'{pid}: {item}' for item in visual_errors)
            profile=image_profiles.get(pid)
            if not profile:
                errors.append(f'{pid}: image-delivery-profiles.json 缺少平台图片交付配置')
                continue
            assets=manifest_data.get('assets',[])
            for asset in assets:
                role=asset.get('role')
                supported=profile.get('supported_roles',list(profile.get('ratio_targets',{})))
                if role not in supported:
                    errors.append(f'{pid}: 图片角色 {role} 不属于该平台支持的交付形态 {supported}')
                if not isinstance(asset.get('publish'),bool):
                    errors.append(f'{pid}: {asset.get("asset_id","图片")}: publish 必须明确为 true/false，与上传能力分开')
                if role in ('inline','lead_inline'):
                    point=asset.get('after_paragraph')
                    if not isinstance(point,int) or isinstance(point,bool) or point<0:
                        errors.append(f'{pid}: {asset.get("asset_id","图片")}: 正文图必须用 after_paragraph 记录实际插入段落，首图可为 0')
            planned=platform.get('feature_ids')
            if planned is not None:
                actual=[a.get('feature_id') for a in assets if a.get('publish')]
                covers=[a for a in assets if a.get('publish') and a.get('content_type')=='cover']
                if not isinstance(planned,list) or not planned or any(not isinstance(f,str) or not f.strip() for f in planned):
                    errors.append(f'{pid}: feature_ids 必须是非空特点 ID 列表')
                elif (any(not isinstance(f,str) or not f.strip() for f in actual)
                      or len(actual)!=len(planned) or len(set(planned))!=len(planned) or set(actual)!=set(planned)):
                    errors.append(f'{pid}: 每个特点必须对应一张独立发布图')
                if (len(covers)!=1 or not platform.get('cover_feature_id')
                        or covers[0].get('feature_id')!=platform.get('cover_feature_id')):
                    errors.append(f'{pid}: 最大特点图须为唯一封面或首图')
                if platform.get('feature_text_mode')=='title_only':
                    for asset in assets:
                        if not asset.get('publish'):
                            continue
                        title=asset.get('feature_title')
                        if (not isinstance(title,str) or not title.strip()
                                or asset.get('text')!=title or '\n' in title):
                            errors.append(f'{pid}: {asset.get("feature_id","图片")} 的图中文字须只包含对应特点主标题')
            targets=profile.get('ratio_targets',{})
            for asset in assets:
                role=asset.get('role')
                if not isinstance(asset.get('content_type'),str) or not asset['content_type'].strip():
                    errors.append(f'{pid}: {asset.get("asset_id","图片")}: 缺少 content_type（cover/diagram/step/comparison/evidence/chart 等）')
                target=targets.get(role)
                if not target:
                    errors.append(f'{pid}: 图片角色 {role} 未配置目标比例')
                    continue
                expected=target.get('ratio')
                try:
                    ew,eh=(float(v) for v in expected.split(':'))
                    width,height=asset.get('width'),asset.get('height')
                    if not isinstance(width,(int,float)) or not isinstance(height,(int,float)) or height<=0:
                        raise ValueError()
                    if abs(width/height-ew/eh)>0.01:
                        errors.append(f'{pid}: {role} 实际比例 {width}:{height} 不符项目目标 {expected}，请按该比例重新排版')
                    if asset.get('requested_ratio')!=expected:
                        errors.append(f'{pid}: {role} requested_ratio 应为 {expected}')
                    if asset.get('ratio_basis')!=target.get('basis'):
                        errors.append(f'{pid}: {role} ratio_basis 应为 {target.get("basis")}')
                    if not asset.get('ratio_source') or not asset.get('ratio_checked_at'):
                        errors.append(f'{pid}: {role} 缺少 ratio_source 或 ratio_checked_at')
                except (AttributeError,TypeError,ValueError):
                    errors.append(f'{pid}: {role} 图片比例配置或尺寸无效')
        except (OSError,ValueError,TypeError,AttributeError) as exc:
            errors.append(f'{pid}: 图片清单读取失败：{exc}')
    return errors


def finalize_bundle(source,destination,legacy_visual_manifest=False):
    source=Path(source).resolve()
    raw=read(source)
    if raw.get('review_schema')=='yj-review-1':raise ValueError('直接终稿入口需要原始内容包；修改后的终稿请用 export')
    quality_errors=validate_content_quality(raw)
    if quality_errors:raise ValueError('内容质量门槛未通过；尚未创建终稿目录：\n'+'\n'.join(quality_errors))
    if not legacy_visual_manifest:
        errors=check_visual_manifests(source,raw)
        if errors:raise ValueError('图片质量验收未通过；请修正清单后重新 finalize。旧内容包可显式使用 --legacy-visual-manifest：\n'+'\n'.join(errors))
    data=import_bundle(source)
    data['visual_quality_gate']='legacy_bypassed' if legacy_visual_manifest else 'passed'
    data['content_quality_gate']='passed'
    destination=Path(destination).resolve()
    if destination.exists():raise FileExistsError('终稿目录已存在，请换新目录避免覆盖')
    destination.mkdir(parents=True)
    final_source=destination/'内容终稿.json'
    write(final_source,data)
    make_review(final_source,destination/'可编辑终稿.html')
    report=export_review(final_source,destination/'上传交接')
    summary={'created_at':stamp(),'source':str(source),'editable_final':str(final_source),'editable_page':str(destination/'可编辑终稿.html'),'handoff':str(destination/'上传交接'),'content_quality_gate':data['content_quality_gate'],'visual_quality_gate':data['visual_quality_gate'],'platforms':report['platforms'],'allocation_status':report['allocation_status'],'uploaded':False}
    write(destination/'终稿交付报告.json',summary)
    return summary


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    for command in ('review','export','finalize'):
        p=sub.add_parser(command);p.add_argument('source',type=Path);p.add_argument('--out',required=True,type=Path)
        if command=='finalize':p.add_argument('--legacy-visual-manifest',action='store_true',help='仅迁移旧内容包时跳过新增的逐图质量验收；不得用于新制图片')
    args=parser.parse_args()
    if args.command=='review':print(make_review(args.source,args.out))
    elif args.command=='export':print(json.dumps(export_review(args.source,args.out),ensure_ascii=False,indent=2))
    else:print(json.dumps(finalize_bundle(args.source,args.out,args.legacy_visual_manifest),ensure_ascii=False,indent=2))


if __name__=='__main__':main()

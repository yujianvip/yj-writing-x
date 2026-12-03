"""提取 XMind 文字结构；不解压附件，不解析视觉布局。"""
import argparse
import json
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

MAX_CONTENT_BYTES = 32 * 1024 * 1024


def clean(value):
    return " ".join(str(value or "").split())


def json_topic(topic, depth, lines, kind="attached"):
    if not isinstance(topic, dict):
        raise ValueError("节点不是对象")
    label = "" if kind == "attached" else f" [{kind}]"
    lines.append("  " * depth + "- " + clean(topic.get("title", "（无标题）")) + label)
    notes = topic.get("notes", {})
    if isinstance(notes, dict):
        plain = notes.get("plain", {})
        note = plain.get("content", "") if isinstance(plain, dict) else plain
        if note:
            lines.append("  " * (depth + 1) + "备注：" + clean(note))
    if topic.get("href"):
        lines.append("  " * (depth + 1) + "链接：" + clean(topic["href"]))
    children = topic.get("children", {})
    if not isinstance(children, dict):
        raise ValueError("children 结构不受支持")
    for group, items in children.items():
        if not isinstance(items, list):
            raise ValueError("子节点列表结构不受支持")
        for child in items:
            json_topic(child, depth + 1, lines, group)


def local(tag):
    return tag.rsplit("}", 1)[-1]


def direct(element, name):
    return next((child for child in element if local(child.tag) == name), None)


def node_text(element):
    return clean("".join(element.itertext())) if element is not None else ""


def xml_topic(topic, depth, lines, kind="attached"):
    label = "" if kind == "attached" else f" [{kind}]"
    lines.append("  " * depth + "- " + (node_text(direct(topic, "title")) or "（无标题）") + label)
    notes = direct(topic, "notes")
    if notes is not None:
        plain = direct(notes, "plain")
        note = node_text(plain if plain is not None else notes)
        if note:
            lines.append("  " * (depth + 1) + "备注：" + note)
    for key, value in topic.attrib.items():
        if local(key) == "href":
            lines.append("  " * (depth + 1) + "链接：" + clean(value))
    children = direct(topic, "children")
    if children is not None:
        for group in children:
            if local(group.tag) == "topics":
                for child in group:
                    if local(child.tag) == "topic":
                        xml_topic(child, depth + 1, lines, group.get("type", "attached"))


def extract(path):
    lines = ["# XMind 文字提取", "", "说明：仅提取节点层级、文字备注和链接；未解读图片、附件、关系线和视觉布局。", ""]
    with zipfile.ZipFile(path) as archive:
        name = next((n for n in ("content.json", "content.xml") if n in archive.namelist()), None)
        if name is None:
            raise ValueError("未找到 content.json 或 content.xml，可能不是受支持的 XMind 文件")
        if archive.getinfo(name).file_size > MAX_CONTENT_BYTES:
            raise ValueError("内容文件超过 32 MiB，请拆分导图")
        content = archive.read(name)
    count = 0
    if name.endswith("json"):
        sheets = json.loads(content.decode("utf-8-sig"))
        if not isinstance(sheets, list):
            raise ValueError("现代 XMind 顶层不是工作表数组")
        for sheet in sheets:
            if not isinstance(sheet, dict) or "rootTopic" not in sheet:
                raise ValueError("工作表缺少 rootTopic")
            lines.extend(["## " + clean(sheet.get("title", "未命名工作表")), ""])
            json_topic(sheet["rootTopic"], 0, lines)
            count += 1
    else:
        if b"<!DOCTYPE" in content.upper() or b"<!ENTITY" in content.upper():
            raise ValueError("不支持包含 DTD 或自定义实体的 XML")
        root = ET.fromstring(content)
        for sheet in root:
            if local(sheet.tag) != "sheet":
                continue
            topic = direct(sheet, "topic")
            if topic is None:
                raise ValueError("工作表缺少根节点")
            lines.extend(["## " + (node_text(direct(sheet, "title")) or "未命名工作表"), ""])
            xml_topic(topic, 0, lines)
            count += 1
    if count == 0:
        raise ValueError("导图没有可读取的工作表")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        result = extract(args.input)
        if args.output:
            # 不覆盖现有提取结果或源文件。
            with args.output.open("x", encoding="utf-8") as stream:
                stream.write(result)
            print(f"已保存：{args.output.resolve()}")
        else:
            print(result, end="")
    except (OSError, ValueError, zipfile.BadZipFile, ET.ParseError, RuntimeError, RecursionError) as exc:
        print(f"XMind 提取失败：{exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

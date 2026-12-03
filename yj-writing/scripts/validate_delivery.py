"""检查实际图片清单；不替代人工视觉检查、图片完整解码或平台规则核验。"""
import argparse
import json
import struct
import sys
from pathlib import Path


def image_info(path):
    data = path.read_bytes()
    if data.startswith(b'\x89PNG\r\n\x1a\n') and len(data) >= 33 and data[12:16] == b'IHDR':
        width, height = struct.unpack('>II', data[16:24])
        return width, height, len(data), 'image/png'
    if data.startswith(b'\xff\xd8'):
        pos = 2
        while pos < len(data):
            if data[pos] != 255:
                raise ValueError('JPEG 标记损坏')
            while pos < len(data) and data[pos] == 255:
                pos += 1
            marker = data[pos]; pos += 1
            if marker in (0xd9, 0xda):
                break
            if marker in (0x01, *range(0xd0, 0xd8)):
                continue
            length = struct.unpack('>H', data[pos:pos+2])[0]
            if length < 2 or pos + length > len(data):
                raise ValueError('JPEG 段长度错误')
            if marker in (0xc0, 0xc1, 0xc2):
                height, width = struct.unpack('>HH', data[pos+3:pos+7])
                return width, height, len(data), 'image/jpeg'
            pos += length
    raise ValueError('不支持的图片头；交付请使用 PNG/JPEG 并保留原始文件')


def validate(manifest, output_root, require_reviewed=False, require_quality_review=False):
    root = output_root.resolve()
    data = json.loads(manifest.read_text(encoding='utf-8-sig'))
    errors = []
    if data.get('schema_version') != '1.0' or not data.get('platform_id'):
        errors.append('清单版本或 platform_id 缺失')
    assets = data.get('assets')
    if not isinstance(assets, list) or not assets:
        return errors + ['assets 必须是非空数组；纯文字任务不应使用图片验收']
    ids, orders = set(), set()
    for asset in assets:
        aid = asset.get('asset_id')
        try:
            if not aid or aid in ids:
                raise ValueError('图片 ID 缺失或重复')
            ids.add(aid)
            order = asset.get('order')
            if not isinstance(order, int) or isinstance(order, bool) or order < 1 or order in orders:
                raise ValueError('order 必须为不重复的正整数')
            orders.add(order)
            if require_reviewed and asset.get('status') != 'reviewed':
                raise ValueError('图片尚未完成视觉检查')
            if require_quality_review:
                review = asset.get('visual_review')
                if not isinstance(review, dict):
                    raise ValueError('缺少 visual_review 目视验收记录')
                for key in ('composition_checked', 'thumbnail_checked', 'whitespace_checked'):
                    if review.get(key) is not True:
                        raise ValueError(f'visual_review.{key} 必须为 true')
                for key in ('whitespace_purpose', 'reviewer_note'):
                    if not isinstance(review.get(key), str) or not review[key].strip():
                        raise ValueError(f'visual_review.{key} 必须写明检查结果')
            relative = asset.get('path')
            if not isinstance(relative, str) or not relative or Path(relative).is_absolute():
                raise ValueError('缺少相对图片路径')
            path = (root / relative).resolve()
            if not path.is_relative_to(root):
                raise ValueError('图片路径越过本次输出目录')
            actual = image_info(path)
            if min(actual[:2]) <= 0:
                raise ValueError('图片尺寸无效')
            for key, value in zip(('width','height','bytes','mime_type'),actual):
                if asset.get(key) != value:
                    raise ValueError(f'{key} 与真实文件不符，应为 {value}')
            if not isinstance(asset.get('ai_generated'), bool):
                raise ValueError('ai_generated 必须明确记录')
        except (OSError, ValueError, IndexError, struct.error) as exc:
            errors.append(f'{aid}: {exc}')
    return errors


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest',type=Path)
    parser.add_argument('--output-root',type=Path,required=True)
    parser.add_argument('--require-reviewed',action='store_true')
    parser.add_argument('--require-quality-review',action='store_true',help='要求逐图记录构图、缩略图与留白目视验收；旧清单可不启用')
    args=parser.parse_args()
    try:
        errors=validate(args.manifest,args.output_root,args.require_reviewed,args.require_quality_review)
    except (OSError, ValueError, AttributeError, TypeError) as exc:
        errors=[str(exc)]
    print(json.dumps({'ok':not errors,'errors':errors},ensure_ascii=False,indent=2))
    return 1 if errors else 0


if __name__=='__main__':
    sys.exit(main())

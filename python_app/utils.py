import colorsys
import json
import os
import re
from PIL import ExifTags, Image, ImageEnhance

EXIF_FIELD_ORDER = (
    "Model",
    "Lens",
    "FocalLength",
    "Aperture",
    "Shutter",
    "ISO",
    "Date",
)

EXIF_FIELD_LABELS = {
    "Model": "相机型号",
    "Lens": "镜头型号",
    "FocalLength": "焦距",
    "Aperture": "光圈",
    "Shutter": "快门",
    "ISO": "ISO",
    "Date": "拍摄日期",
}

DEFAULT_EXIF_FIELDS = EXIF_FIELD_ORDER
DEFAULT_SELECTED_EXIF_FIELDS = (
    "Model",
    "Lens",
    "FocalLength",
    "Aperture",
    "Shutter",
    "ISO",
)
APP_DIR = os.path.dirname(__file__)
ZHONGGUOSE_JSON_PATH = os.path.join(APP_DIR, "zhongguose_colors.json")
PROJECT_FONT_DIRS = [
    os.path.join(APP_DIR, "fonts"),
    os.path.join(os.path.dirname(APP_DIR), "fonts"),
]
_ZHONGGUOSE_CACHE = None


def _font_candidates(*filenames):
    candidates = []
    for filename in filenames:
        if os.path.isabs(filename):
            candidates.append(filename)
            continue
        candidates.append(filename)
        for font_dir in PROJECT_FONT_DIRS:
            candidates.append(os.path.join(font_dir, filename))
    return candidates

FONT_PRESETS = {
    "clean": {
        "label": "Times New Roman",
        "candidates": _font_candidates(
            "times.ttf",
            "timesbd.ttf",
            "Times New Roman.ttf",
            "/System/Library/Fonts/Supplemental/Times New Roman.ttf",
            "/usr/share/fonts/truetype/liberation2/LiberationSerif-Regular.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
        ),
        "cjk_candidates": _font_candidates(
            "NotoSerifCJKsc-Regular.otf",
            "SourceHanSerifCN-Regular.otf",
            "NotoSerifSC-Regular.otf",
            "msyh.ttc",
            "msyh.ttf",
            "simsun.ttc",
            "simhei.ttf",
            "C:/Windows/Fonts/msyh.ttc",
            "C:/Windows/Fonts/simsun.ttc",
            "/System/Library/Fonts/PingFang.ttc",
            "/System/Library/Fonts/Hiragino Sans GB.ttc",
            "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        ),
    },
    "serif": {
        "label": "复古衬线",
        "candidates": _font_candidates(
            "CrimsonText-Regular.ttf",
            "georgia.ttf",
            "times.ttf",
            "timesbd.ttf",
            "/System/Library/Fonts/Supplemental/Times New Roman.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
        ),
        "cjk_candidates": _font_candidates(
            "NotoSerifCJKsc-Regular.otf",
            "SourceHanSerifCN-Regular.otf",
            "NotoSerifSC-Regular.otf",
            "simkai.ttf",
            "STKAITI.TTF",
            "C:/Windows/Fonts/simkai.ttf",
            "C:/Windows/Fonts/STKAITI.TTF",
            "/System/Library/Fonts/STHeiti Light.ttc",
            "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc",
        ),
    },
    "mono": {
        "label": "经典打字机",
        "candidates": _font_candidates(
            "IBMPlexMono-Regular.ttf",
            "cour.ttf",
            "courbd.ttf",
            "Courier New.ttf",
            "CascadiaMono.ttf",
            "cour.ttf",
            "consola.ttf",
            "/System/Library/Fonts/Courier.dfont",
            "/System/Library/Fonts/Menlo.ttc",
            "/usr/share/fonts/truetype/liberation2/LiberationMono-Regular.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        ),
        "cjk_candidates": _font_candidates(
            "NotoSansCJKsc-Regular.otf",
            "SourceHanSansCN-Regular.otf",
            "NotoSansSC-Regular.otf",
            "msyh.ttc",
            "Deng.ttf",
            "C:/Windows/Fonts/msyh.ttc",
            "C:/Windows/Fonts/Deng.ttf",
            "/System/Library/Fonts/PingFang.ttc",
            "/usr/share/fonts/opentype/noto/NotoSansMonoCJK-Regular.ttc",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        ),
    },
    "signature": {
        "label": "签名手写",
        "candidates": _font_candidates(
            "LXGWWenKai-Regular.ttf",
            "segoesc.ttf",
            "Segoe Script.ttf",
            "comic.ttf",
            "comicbd.ttf",
            "/System/Library/Fonts/Supplemental/Brush Script.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf",
        ),
        "cjk_candidates": _font_candidates(
            "LXGWWenKai-Regular.ttf",
            "MaShanZheng-Regular.ttf",
            "ZCOOLXiaoWei-Regular.ttf",
            "STXINGKA.TTF",
            "simkai.ttf",
            "STKAITI.TTF",
            "msyh.ttc",
            "C:/Windows/Fonts/STXINGKA.TTF",
            "C:/Windows/Fonts/simkai.ttf",
            "C:/Windows/Fonts/STKAITI.TTF",
            "C:/Windows/Fonts/msyh.ttc",
            "/System/Library/Fonts/Kaiti.ttc",
            "/System/Library/Fonts/PingFang.ttc",
            "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        ),
    },
    "elegant": {
        "label": "优雅衬线",
        "candidates": _font_candidates(
            "CrimsonText-Regular.ttf",
            "georgia.ttf",
            "cambria.ttc",
            "C:/Windows/Fonts/cambria.ttc",
            "/System/Library/Fonts/NewYork.ttf",
            "/usr/share/fonts/truetype/liberation2/LiberationSerif-Italic.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
        ),
        "cjk_candidates": _font_candidates(
            "NotoSerifCJKsc-Regular.otf",
            "SourceHanSerifCN-Regular.otf",
            "NotoSerifSC-Regular.otf",
            "simsun.ttc",
            "simkai.ttf",
            "C:/Windows/Fonts/simsun.ttc",
            "C:/Windows/Fonts/simkai.ttf",
            "/System/Library/Fonts/Songti.ttc",
            "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc",
        ),
    },
    "modern_cn": {
        "label": "中文雅黑",
        "candidates": _font_candidates(
            "NotoSansCJKsc-Regular.otf",
            "SourceHanSansCN-Regular.otf",
            "NotoSansSC-Regular.otf",
            "msyh.ttc",
            "Deng.ttf",
            "C:/Windows/Fonts/msyh.ttc",
            "C:/Windows/Fonts/Deng.ttf",
            "/System/Library/Fonts/PingFang.ttc",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        ),
        "cjk_candidates": _font_candidates(
            "NotoSansCJKsc-Regular.otf",
            "SourceHanSansCN-Regular.otf",
            "NotoSansSC-Regular.otf",
            "msyh.ttc",
            "Deng.ttf",
            "C:/Windows/Fonts/msyh.ttc",
            "C:/Windows/Fonts/Deng.ttf",
            "/System/Library/Fonts/PingFang.ttc",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        ),
    },
    "cn_handwritten": {
        "label": "中文手写",
        "candidates": _font_candidates(
            "LXGWWenKai-Regular.ttf",
            "MaShanZheng-Regular.ttf",
            "ZCOOLXiaoWei-Regular.ttf",
            "simkai.ttf",
            "STKAITI.TTF",
            "C:/Windows/Fonts/simkai.ttf",
            "C:/Windows/Fonts/STKAITI.TTF",
            "/System/Library/Fonts/Kaiti.ttc",
            "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc",
        ),
        "cjk_candidates": _font_candidates(
            "LXGWWenKai-Regular.ttf",
            "MaShanZheng-Regular.ttf",
            "ZCOOLXiaoWei-Regular.ttf",
            "simkai.ttf",
            "STKAITI.TTF",
            "C:/Windows/Fonts/simkai.ttf",
            "C:/Windows/Fonts/STKAITI.TTF",
            "/System/Library/Fonts/Kaiti.ttc",
            "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc",
        ),
    },
}

DEFAULT_EXIF_FONT = "mono"
DEFAULT_SIGNATURE_FONT = "signature"
STYLE_PRESETS = {
    "minimal": {
        "label": "极简器材党",
        "filter": "original",
        "border_style": "simple",
        "border_color": (255, 255, 255),
        "text_color": (15, 23, 42),
        "signature_font": "signature",
        "exif_font": "mono",
        "portrait_text_layout": "auto",
        "theme": "light",
    },
    "documentary": {
        "label": "胶片纪实",
        "filter": "warm",
        "border_style": "film",
        "border_color": (20, 20, 20),
        "text_color": (255, 255, 255),
        "signature_font": "signature",
        "exif_font": "mono",
        "portrait_text_layout": "right",
        "theme": "light",
    },
    "polaroid": {
        "label": "宝丽来日常",
        "filter": "fade",
        "border_style": "polaroid",
        "border_color": (248, 247, 242),
        "text_color": (54, 49, 43),
        "signature_font": "cn_handwritten",
        "exif_font": "elegant",
        "portrait_text_layout": "bottom",
        "theme": "light",
    },
    "portrait_story": {
        "label": "竖图故事感",
        "filter": "cool",
        "border_style": "blurfill",
        "border_color": (16, 24, 40),
        "text_color": (255, 255, 255),
        "signature_font": "cn_handwritten",
        "exif_font": "modern_cn",
        "portrait_text_layout": "right",
        "theme": "light",
    },
}

DEFAULT_ZHONGGUOSE_PALETTE = [
    {"name": "乳白", "pinyin": "rubai", "hex": "#f9f4dc", "RGB": [249, 244, 220]},
    {"name": "杏仁黄", "pinyin": "xingrenhuang", "hex": "#f7e8aa", "RGB": [247, 232, 170]},
    {"name": "暮山紫", "pinyin": "mushanzi", "hex": "#4a4035", "RGB": [74, 64, 53]},
    {"name": "松花绿", "pinyin": "songhualv", "hex": "#bce672", "RGB": [188, 230, 114]},
    {"name": "苍筤绿", "pinyin": "canglanglv", "hex": "#a4cab6", "RGB": [164, 202, 182]},
    {"name": "天水碧", "pinyin": "tianshuibi", "hex": "#5aa4ae", "RGB": [90, 164, 174]},
    {"name": "鸢尾蓝", "pinyin": "yuanweilan", "hex": "#158bb8", "RGB": [21, 139, 184]},
    {"name": "群青", "pinyin": "qunqing", "hex": "#2e59a7", "RGB": [46, 89, 167]},
    {"name": "苍蓝", "pinyin": "canglan", "hex": "#134857", "RGB": [19, 72, 87]},
    {"name": "栗紫", "pinyin": "lizi", "hex": "#5d3f51", "RGB": [93, 63, 81]},
    {"name": "藕荷", "pinyin": "ouhe", "hex": "#edd1d8", "RGB": [237, 209, 216]},
    {"name": "银朱", "pinyin": "yinzhu", "hex": "#f43e06", "RGB": [244, 62, 6]},
]


def clamp(value, minimum, maximum):
    return max(minimum, min(maximum, value))


def rgb_luminance(rgb):
    r, g, b = [channel / 255.0 for channel in rgb]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def get_contrasting_text_color(rgb):
    return (255, 255, 255) if rgb_luminance(rgb) < 0.52 else (15, 23, 42)


def blend_rgb(top_rgb, base_rgb, opacity):
    opacity = clamp(float(opacity), 0.0, 1.0)
    return tuple(
        int(round(base_channel * (1.0 - opacity) + top_channel * opacity))
        for top_channel, base_channel in zip(top_rgb, base_rgb)
    )


def _rgb_to_hsv(rgb):
    return colorsys.rgb_to_hsv(*(channel / 255.0 for channel in rgb))


def load_zhongguose_palette():
    global _ZHONGGUOSE_CACHE
    if _ZHONGGUOSE_CACHE is not None:
        return _ZHONGGUOSE_CACHE

    palette_data = DEFAULT_ZHONGGUOSE_PALETTE
    if os.path.exists(ZHONGGUOSE_JSON_PATH):
        try:
            with open(ZHONGGUOSE_JSON_PATH, "r", encoding="utf-8") as file:
                palette_data = json.load(file)
        except Exception:
            palette_data = DEFAULT_ZHONGGUOSE_PALETTE

    normalized = []
    for item in palette_data:
        rgb = item.get("RGB") or item.get("rgb")
        if not rgb or len(rgb) < 3:
            continue
        normalized.append(
            {
                "name": item.get("name", ""),
                "pinyin": item.get("pinyin", ""),
                "hex": item.get("hex", ""),
                "rgb": (int(rgb[0]), int(rgb[1]), int(rgb[2])),
            }
        )
    _ZHONGGUOSE_CACHE = normalized or [
        {
            "name": item["name"],
            "pinyin": item["pinyin"],
            "hex": item["hex"],
            "rgb": tuple(item["RGB"]),
        }
        for item in DEFAULT_ZHONGGUOSE_PALETTE
    ]
    return _ZHONGGUOSE_CACHE


def extract_representative_image_color(image):
    if image is None:
        return (248, 247, 242)

    thumb = image.convert("RGB").copy()
    thumb.thumbnail((96, 96), Image.Resampling.LANCZOS)
    quantized = thumb.quantize(colors=8, method=Image.Quantize.FASTOCTREE).convert("RGB")
    colors = quantized.getcolors(maxcolors=96 * 96) or []
    if not colors:
        colors = [(1, thumb.resize((1, 1), Image.Resampling.BILINEAR).getpixel((0, 0)))]

    weighted_r = weighted_g = weighted_b = total_weight = 0.0
    for count, rgb in sorted(colors, key=lambda item: item[0], reverse=True)[:6]:
        hue, saturation, value = _rgb_to_hsv(rgb)
        if value < 0.08:
            continue
        weight = count * (0.75 + saturation * 0.75)
        weighted_r += rgb[0] * weight
        weighted_g += rgb[1] * weight
        weighted_b += rgb[2] * weight
        total_weight += weight

    if total_weight <= 0:
        rgb = thumb.resize((1, 1), Image.Resampling.BILINEAR).getpixel((0, 0))
        return tuple(int(channel) for channel in rgb)

    return (
        int(weighted_r / total_weight),
        int(weighted_g / total_weight),
        int(weighted_b / total_weight),
    )


def extract_dominant_image_colors(image, limit=6):
    if image is None:
        return [{"rgb": (248, 247, 242), "weight": 1.0, "hsv": _rgb_to_hsv((248, 247, 242))}]

    thumb = image.convert("RGB").copy()
    thumb.thumbnail((96, 96), Image.Resampling.LANCZOS)
    quantized = thumb.quantize(colors=8, method=Image.Quantize.FASTOCTREE).convert("RGB")
    colors = quantized.getcolors(maxcolors=96 * 96) or []
    if not colors:
        rgb = thumb.resize((1, 1), Image.Resampling.BILINEAR).getpixel((0, 0))
        return [{"rgb": tuple(int(channel) for channel in rgb), "weight": 1.0, "hsv": _rgb_to_hsv(rgb)}]

    total_count = sum(count for count, _ in colors) or 1
    dominant = []
    for count, rgb in sorted(colors, key=lambda item: item[0], reverse=True)[:limit]:
        hsv = _rgb_to_hsv(rgb)
        if hsv[2] < 0.05:
            continue
        dominant.append(
            {
                "rgb": tuple(int(channel) for channel in rgb),
                "weight": count / total_count,
                "hsv": hsv,
            }
        )
    return dominant or [{"rgb": (248, 247, 242), "weight": 1.0, "hsv": _rgb_to_hsv((248, 247, 242))}]


def _blend_rgb(rgb_a, rgb_b, ratio):
    return tuple(
        int(round(channel_a * (1.0 - ratio) + channel_b * ratio))
        for channel_a, channel_b in zip(rgb_a, rgb_b)
    )


def _style_target_luminance(border_style):
    return {
        "simple": 0.9,
        "polaroid": 0.93,
        "film": 0.22,
        "blurfill": 0.35,
    }.get(border_style, 0.82)


def _score_palette_item(rgb, seed_rgb, seed_hsv, border_style, weights, penalty_mode):
    hue, saturation, _ = _rgb_to_hsv(rgb)
    seed_h, seed_s, _ = seed_hsv
    hue_diff = min(abs(hue - seed_h), 1.0 - abs(hue - seed_h))
    saturation_diff = abs(saturation - seed_s)
    luminance = rgb_luminance(rgb)
    luminance_diff = abs(luminance - _style_target_luminance(border_style))
    distance = (
        ((rgb[0] - seed_rgb[0]) ** 2 + (rgb[1] - seed_rgb[1]) ** 2 + (rgb[2] - seed_rgb[2]) ** 2)
        ** 0.5
    ) / 441.67295593
    score = (
        distance * weights["distance"]
        + hue_diff * weights["hue"]
        + saturation_diff * weights["saturation"]
        + luminance_diff * weights["luminance"]
    )
    if penalty_mode == "original":
        if border_style in {"simple", "polaroid"} and luminance < 0.52:
            score += 0.22
        if border_style in {"film", "blurfill"} and luminance > 0.7:
            score += 0.18
    elif penalty_mode == "coordination":
        if border_style in {"simple", "polaroid"} and luminance < 0.58:
            score += 0.28
        if border_style in {"film", "blurfill"} and luminance > 0.66:
            score += 0.24
        if border_style == "blurfill" and saturation > 0.72:
            score += 0.08
    return score


def _pick_palette_match(palette, seed_rgb, border_style, weights, penalty_mode, excluded_hexes=None):
    excluded_hexes = set(excluded_hexes or [])
    seed_hsv = _rgb_to_hsv(seed_rgb)
    ranked = []
    for item in palette:
        score = _score_palette_item(item["rgb"], seed_rgb, seed_hsv, border_style, weights, penalty_mode)
        ranked.append((score, item))
    ranked.sort(key=lambda entry: entry[0])
    for score, item in ranked:
        if item["hex"] not in excluded_hexes:
            return item, score
    return ranked[0][1], ranked[0][0]


def recommend_zhongguose_candidates(image, border_style="simple"):
    palette = load_zhongguose_palette()
    representative_seed = extract_representative_image_color(image)
    dominant_colors = extract_dominant_image_colors(image)
    accent_choice = max(
        dominant_colors,
        key=lambda item: item["weight"] * (0.55 + item["hsv"][1] * 0.9 + item["hsv"][2] * 0.35),
    )
    coordination_seed = _blend_rgb(representative_seed, accent_choice["rgb"], 0.35)

    strategies = [
        {
            "id": "representative",
            "label": "候选 1：代表色直匹配",
            "description": "更贴近照片主色，适合主体色明确的画面",
            "seed_rgb": representative_seed,
            "weights": {"distance": 0.72, "hue": 0.14, "saturation": 0.06, "luminance": 0.22},
            "penalty_mode": "representative",
        },
        {
            "id": "coordination",
            "label": "候选 2：协调优先",
            "description": "综合主色和高辨识色块，适合星空、夜景等复杂场景",
            "seed_rgb": coordination_seed,
            "weights": {"distance": 0.40, "hue": 0.30, "saturation": 0.12, "luminance": 0.42},
            "penalty_mode": "coordination",
        },
        {
            "id": "classic",
            "label": "候选 3：经典近邻",
            "description": "沿用原本算法，作为保守稳妥的兜底方案",
            "seed_rgb": representative_seed,
            "weights": {"distance": 0.58, "hue": 0.24, "saturation": 0.08, "luminance": 0.34},
            "penalty_mode": "original",
        },
    ]

    excluded_hexes = set()
    results = []
    for strategy in strategies:
        matched, score = _pick_palette_match(
            palette,
            strategy["seed_rgb"],
            border_style,
            strategy["weights"],
            strategy["penalty_mode"],
            excluded_hexes=excluded_hexes,
        )
        excluded_hexes.add(matched["hex"])
        results.append(
            {
                "id": strategy["id"],
                "label": strategy["label"],
                "description": strategy["description"],
                "name": matched["name"],
                "pinyin": matched["pinyin"],
                "hex": matched["hex"],
                "rgb": matched["rgb"],
                "text_color": get_contrasting_text_color(matched["rgb"]),
                "seed_rgb": strategy["seed_rgb"],
                "score": round(score, 4),
            }
        )
    return results


def recommend_zhongguose_palette(image, border_style="simple", candidate_index=0):
    candidates = recommend_zhongguose_candidates(image, border_style)
    if not candidates:
        return {
            "name": "素白",
            "pinyin": "subai",
            "hex": "#F8F7F2",
            "rgb": (248, 247, 242),
            "text_color": get_contrasting_text_color((248, 247, 242)),
            "seed_rgb": (248, 247, 242),
        }
    candidate_index = max(0, min(int(candidate_index or 0), len(candidates) - 1))
    return candidates[candidate_index]


def sanitize_exif_text(value):
    if value is None:
        return ""

    if isinstance(value, bytes):
        try:
            value = value.decode("utf-8", errors="ignore")
        except Exception:
            value = value.decode(errors="ignore")

    value = str(value).replace("\x00", " ").strip()
    cleaned_chars = []
    for char in value:
        if char in ("\n", "\r", "\t"):
            cleaned_chars.append(" ")
        elif char.isprintable():
            cleaned_chars.append(char)

    sanitized = "".join(cleaned_chars)
    return " ".join(sanitized.split())


def normalize_camera_model(make, model):
    make = sanitize_exif_text(make).upper()
    model = sanitize_exif_text(model).upper()
    if not make and not model:
        return ""

    company_words = {
        "CO", "CO.", "COMPANY", "CORP", "CORP.", "CORPORATION",
        "INC", "INC.", "LIMITED", "LTD", "LTD.", "DIGITAL",
        "IMAGING", "CAMERA", "CORPORATE",
    }

    def clean_tokens(text):
        text = re.sub(r"[_/]+", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        tokens = []
        for token in text.split(" "):
            stripped = re.sub(r"[^A-Z0-9\-\+]", "", token)
            if not stripped or stripped in company_words:
                continue
            if not tokens or tokens[-1] != stripped:
                tokens.append(stripped)
        return tokens

    make_tokens = clean_tokens(make)
    model_tokens = clean_tokens(model)

    if make_tokens and model_tokens[: len(make_tokens)] == make_tokens:
        combined_tokens = model_tokens
    else:
        combined_tokens = make_tokens + model_tokens

    deduped = []
    for token in combined_tokens:
        if not deduped or deduped[-1] != token:
            deduped.append(token)

    result = " ".join(deduped)
    result = re.sub(r"\bZ\s+([0-9]{1,2})\b", r"Z\1", result)
    result = re.sub(r"\bD\s+([0-9]{2,4})\b", r"D\1", result)
    result = re.sub(r"\bEOS\s+R\s+([0-9A-Z]+)\b", r"EOS R\1", result)
    result = re.sub(r"\s+", " ", result).strip()
    return result

def get_exif_data(image):
    """
    提取关键的 EXIF 数据 (相机型号, 镜头, 光圈, 快门, ISO, 日期)
    """
    exif_data = {
        'Model': '', 'Lens': '', 'Aperture': '', 
        'Shutter': '', 'ISO': '', 'Date': '', 'FocalLength': ''
    }
    
    # 获取原始 EXIF 数据
    if not hasattr(image, '_getexif') or image._getexif() is None:
        return exif_data

    try:
        exif_raw = {
            ExifTags.TAGS[k]: v
            for k, v in image._getexif().items()
            if k in ExifTags.TAGS
        }
    except Exception:
        return exif_data

    # 1. 相机型号
    model = sanitize_exif_text(exif_raw.get('Model', ''))
    make = sanitize_exif_text(exif_raw.get('Make', ''))
    exif_data['Model'] = normalize_camera_model(make, model)
    
    # 2. 镜头型号
    exif_data['Lens'] = sanitize_exif_text(exif_raw.get('LensModel', ''))

    # 3. 日期 (默认只保留日期，不带具体时间)
    date_str = sanitize_exif_text(exif_raw.get('DateTimeOriginal', ''))
    if date_str:
        try:
            parts = date_str.split(' ')
            date_part = parts[0].replace(':', '.')
            exif_data['Date'] = date_part
        except:
            exif_data['Date'] = date_str

    # 4. ISO
    iso = exif_raw.get('ISOSpeedRatings')
    if isinstance(iso, tuple): iso = iso[0] # 有时是元组
    if iso: exif_data['ISO'] = f"ISO {iso}"

    # 辅助函数：处理分数/有理数
    def get_float(rational):
        if isinstance(rational, tuple) and len(rational) == 2:
             if rational[1] == 0: return 0.0
             return float(rational[0]) / float(rational[1])
        try:
            return float(rational)
        except:
            return 0.0

    # 5. 光圈 (FNumber)
    f_number = exif_raw.get('FNumber')
    if f_number:
        val = get_float(f_number)
        if val > 0:
            exif_data['Aperture'] = f"f/{val:.1f}"

    # 6. 快门速度 (ExposureTime)
    exposure_time = exif_raw.get('ExposureTime')
    if exposure_time:
        val = get_float(exposure_time)
        if val > 0:
            if val < 1:
                recip = int(round(1.0 / val))
                exif_data['Shutter'] = f"1/{recip}s"
            else:
                exif_data['Shutter'] = f"{val}s"

    # 7. 焦距
    focal = exif_raw.get('FocalLength')
    if focal:
        val = get_float(focal)
        if val > 0:
            exif_data['FocalLength'] = f"{int(val)}mm"

    return exif_data


def normalize_exif_fields(fields, fallback_to_default=True):
    if fields is None:
        return list(DEFAULT_SELECTED_EXIF_FIELDS) if fallback_to_default else []

    normalized = []
    for field in fields:
        if field in EXIF_FIELD_ORDER and field not in normalized:
            normalized.append(field)

    if normalized:
        return normalized

    return list(DEFAULT_SELECTED_EXIF_FIELDS) if fallback_to_default else []


def build_watermark_groups(exif_data, exif_fields=None, custom_text=""):
    selected_fields = normalize_exif_fields(
        exif_fields,
        fallback_to_default=exif_fields is None,
    )
    custom_text = (custom_text or "").strip()

    groups = []
    if custom_text:
        groups.append(
            {
                "segments": [custom_text],
                "separator": "",
                "wrap_mode": "plain",
                "font_role": "signature",
            }
        )

    identity_fields = [field for field in ("Model", "Lens") if field in selected_fields]
    capture_fields = [
        field
        for field in ("FocalLength", "Aperture", "Shutter", "ISO", "Date")
        if field in selected_fields
    ]
    extra_fields = [
        field for field in selected_fields if field not in identity_fields + capture_fields
    ]

    identity_values = [exif_data.get(field, "").strip() for field in identity_fields if exif_data.get(field, "").strip()]
    if identity_values:
        groups.append(
            {
                "segments": identity_values,
                "separator": "  ",
                "wrap_mode": "segments",
                "font_role": "exif",
            }
        )

    capture_values = [exif_data.get(field, "").strip() for field in capture_fields if exif_data.get(field, "").strip()]
    if capture_values:
        groups.append(
            {
                "segments": capture_values,
                "separator": " | ",
                "wrap_mode": "segments",
                "font_role": "exif",
            }
        )

    for field in extra_fields:
        value = exif_data.get(field, "").strip()
        if value:
            groups.append(
                {
                    "segments": [value],
                    "separator": "",
                    "wrap_mode": "plain",
                    "font_role": "exif",
                }
            )

    return groups

def apply_film_simulation(image, style='original'):
    """
    应用胶片模拟滤镜
    style: 'original', 'warm', 'cool', 'bw', 'fade'
    """
    if style == 'original':
        return image
        
    if image.mode != 'RGB':
        image = image.convert('RGB')

    if style == 'warm':
        # 增加对比度 (+15%)
        enhancer = ImageEnhance.Contrast(image)
        image = enhancer.enhance(1.15)
        # 调整饱和度 (-15% 稍微褪色)
        enhancer = ImageEnhance.Color(image)
        image = enhancer.enhance(0.85)
        # 添加暖色调 (红色通道微增，蓝色通道微减)
        r, g, b = image.split()
        r = r.point(lambda i: int(max(0, min(255, i * 1.05))))
        b = b.point(lambda i: int(max(0, min(255, i * 0.95))))
        image = Image.merge('RGB', (r, g, b))

    elif style == 'cool':
        # 增加对比度
        enhancer = ImageEnhance.Contrast(image)
        image = enhancer.enhance(1.1)
        # 降低饱和度
        enhancer = ImageEnhance.Color(image)
        image = enhancer.enhance(0.9)
        # 添加冷色调
        r, g, b = image.split()
        r = r.point(lambda i: int(max(0, min(255, i * 0.95))))
        b = b.point(lambda i: int(max(0, min(255, i * 1.05))))
        image = Image.merge('RGB', (r, g, b))

    elif style == 'bw':
        # 黑白高对比
        enhancer = ImageEnhance.Color(image)
        image = enhancer.enhance(0.0) # 去色
        enhancer = ImageEnhance.Contrast(image)
        image = enhancer.enhance(1.2) # 增加对比度

    elif style == 'fade':
        # 褪色低对比
        enhancer = ImageEnhance.Contrast(image)
        image = enhancer.enhance(0.9)
        enhancer = ImageEnhance.Brightness(image)
        image = enhancer.enhance(1.1)
        enhancer = ImageEnhance.Color(image)
        image = enhancer.enhance(0.7)
    
    return image

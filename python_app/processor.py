import os
from PIL import Image, ImageOps, ImageDraw, ImageFont, ImageFilter
from utils import (
    apply_film_simulation,
    blend_rgb,
    build_watermark_groups,
    DEFAULT_EXIF_FONT,
    DEFAULT_SIGNATURE_FONT,
    FONT_PRESETS,
    STYLE_PRESETS,
    get_exif_data,
    normalize_exif_fields,
    sanitize_exif_text,
)

class ImageProcessor:
    def __init__(self, font_path=None):
        self.font_path = font_path or self._get_default_font()
        self._font_cache = {}
    
    def _get_default_font(self):
        # 尝试加载常见字体
        fonts = [
            "arial.ttf", "Arial.ttf", # Windows
            "/System/Library/Fonts/Helvetica.ttc", # Mac
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf" # Linux
        ]
        for f in fonts:
            try:
                ImageFont.truetype(f, 10)
                return f
            except:
                continue
        return None

    def _contains_cjk(self, text):
        return any(
            "\u4e00" <= char <= "\u9fff"
            or "\u3400" <= char <= "\u4dbf"
            or "\u3040" <= char <= "\u30ff"
            or "\uac00" <= char <= "\ud7af"
            for char in (text or "")
        )

    def _resolve_font_path(self, preset_name, sample_text=""):
        cache_key = (preset_name or "default", self._contains_cjk(sample_text))
        if cache_key in self._font_cache:
            return self._font_cache[cache_key]

        preset = FONT_PRESETS.get(preset_name, {})
        candidates = list(preset.get("candidates", []))
        if self._contains_cjk(sample_text):
            candidates = list(preset.get("cjk_candidates", [])) + candidates

        fallback_preset = FONT_PRESETS.get("modern_cn" if self._contains_cjk(sample_text) else "clean", {})
        fallback_candidates = list(fallback_preset.get("candidates", []))

        for candidate in candidates + fallback_candidates:
            try:
                ImageFont.truetype(candidate, 12)
                self._font_cache[cache_key] = candidate
                return candidate
            except Exception:
                continue

        self._font_cache[cache_key] = self.font_path
        return self.font_path

    def process_image(self, image_path, config, max_size=None):
        """
        处理单张图片
        config: {
            'filter': 'original' | 'warm' | 'cool' | 'bw' | 'fade',
            'border_style': 'simple' | 'polaroid' | 'film',
            'border_color': (255, 255, 255),
            'text_color': (0, 0, 0),
            'show_exif': True,
            'exif_fields': ['Model', 'Lens', 'ISO'],
            'manual_exif': {'Model': 'NIKON Z 5'},
            'portrait_text_layout': 'auto',
            'exif_font': 'mono',
            'signature_font': 'signature',
            'custom_text': '',
            'text_anchor': 'auto',
            'text_offset_x': 0,
            'text_offset_y': 0,
            'output_format': 'jpeg',
            'jpeg_quality': 95,
            'keep_exif': False,
            'max_output_width': 0,
            'scale': 1.0  # 缩放比例
        }
        max_size: tuple (width, height) or None. 如果设置，将限制处理后的图片大小（用于快速预览）
        """
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"Image not found: {image_path}")

        # 1. 加载并旋转
        try:
            original_img = Image.open(image_path)
            img = ImageOps.exif_transpose(original_img)
            
            # 如果是预览模式，先缩小原图
            if max_size:
                img.thumbnail(max_size, Image.Resampling.LANCZOS)
                
        except Exception as e:
            raise Exception(f"Failed to load image: {e}")

        # 2. 提取 EXIF (尽量从原图提取，如果没有被旋转破坏的话)
        # 注意：ImageOps.exif_transpose 返回的新图可能丢失原始 Exif，所以最好用 original_img 提取
        # 但 thumbnail 后的 img 已经丢失了原始 Exif 字典，所以我们必须在 resize 前提取，或者依赖 original_img
        exif_data = get_exif_data(original_img)
        
        # 3. 应用滤镜
        filter_type = config.get('filter', 'original')
        render_watermark = config.get('render_watermark', True)
        img = apply_film_simulation(img, filter_type)

        # 4. 添加边框
        preset_key = config.get("style_preset")
        preset = STYLE_PRESETS.get(preset_key, {})
        style = config.get('border_style') or preset.get('border_style', 'simple')
        border_color = config.get('border_color') or preset.get('border_color', (255, 255, 255))
        text_color = config.get('text_color') or preset.get('text_color', (0, 0, 0))
        signature_image_path = config.get('signature_image_path', '')
        signature_image_scale = int(config.get('signature_image_scale', 100) or 100)
        signature_image_opacity = int(config.get('signature_image_opacity', 100) or 100)
        signature_image_offsets = (
            int(config.get('signature_image_offset_x', 0) or 0),
            int(config.get('signature_image_offset_y', 0) or 0),
        )
        signature_text_scale = int(config.get('signature_text_scale', 145) or 145)
        manual_exif = config.get('manual_exif', {})
        border_opacity = int(config.get('border_opacity', 100) or 100)
        text_offsets = (
            int(config.get('text_offset_x', 0) or 0),
            int(config.get('text_offset_y', 0) or 0),
        )
        exif_data = self._merge_exif_data(exif_data, manual_exif)
        watermark_groups = self._build_watermark_groups_from_config(config, exif_data)
        if signature_image_path:
            watermark_groups.insert(
                0,
                {
                    "kind": "image",
                    "path": signature_image_path,
                    "font_role": "signature",
                    "scale": signature_image_scale,
                    "opacity": signature_image_opacity,
                    "offset": signature_image_offsets,
                },
            )
        font_config = self._build_font_config(config, preset)
        layout_plan = self.build_watermark_layout_plan(
            img,
            config,
            watermark_groups,
            font_config=font_config,
            preset=preset,
        )

        if style == 'polaroid':
            return self._add_polaroid_border(
                img,
                border_color,
                text_color,
                layout_plan,
                render_watermark,
                text_offsets,
                border_opacity,
            )
        elif style == 'film':
            return self._add_film_border(
                img,
                text_color,
                layout_plan,
                render_watermark,
                text_offsets,
                border_color,
                border_opacity,
            )
        elif style == 'blurfill':
            return self._add_blur_fill_border(
                img,
                border_color,
                text_color,
                layout_plan,
                render_watermark,
                text_offsets,
                border_opacity,
            )
        else: # simple
            return self._add_simple_border(
                img,
                border_color,
                text_color,
                layout_plan,
                render_watermark,
                text_offsets,
                border_opacity,
            )

    def _get_font(self, size, preset_name=None, sample_text=""):
        try:
            font_path = self._resolve_font_path(preset_name, sample_text) if preset_name else self.font_path
            if font_path:
                return ImageFont.truetype(font_path, size)
            return ImageFont.load_default()
        except:
            return ImageFont.load_default()

    def _merge_exif_data(self, exif_data, manual_exif):
        merged = dict(exif_data)
        for field, value in (manual_exif or {}).items():
            manual_value = sanitize_exif_text(value)
            if field in merged and manual_value:
                merged[field] = manual_value
        return merged

    def _measure_text(self, draw, font, text):
        bbox = draw.textbbox((0, 0), text, font=font)
        return bbox[2] - bbox[0], bbox[3] - bbox[1]

    def _wrap_plain_text(self, draw, font, text, max_width):
        if not text:
            return []

        text = text.strip()
        if not text:
            return []

        if self._measure_text(draw, font, text)[0] <= max_width:
            return [text]

        words = text.split()
        if len(words) > 1:
            lines = []
            current = words[0]
            for word in words[1:]:
                candidate = f"{current} {word}"
                if self._measure_text(draw, font, candidate)[0] <= max_width:
                    current = candidate
                else:
                    lines.append(current)
                    current = word
            if current:
                lines.append(current)
            return lines

        lines = []
        current = ""
        for char in text:
            candidate = f"{current}{char}"
            if current and self._measure_text(draw, font, candidate)[0] > max_width:
                lines.append(current)
                current = char
            else:
                current = candidate

        if current:
            lines.append(current)

        return lines

    def _wrap_segments(self, draw, font, segments, separator, max_width):
        if not segments:
            return []

        lines = []
        current = segments[0]
        for segment in segments[1:]:
            candidate = f"{current}{separator}{segment}"
            if self._measure_text(draw, font, candidate)[0] <= max_width:
                current = candidate
            else:
                lines.append(current)
                current = segment

        if current:
            lines.append(current)

        wrapped_lines = []
        for line in lines:
            if self._measure_text(draw, font, line)[0] <= max_width:
                wrapped_lines.append(line)
            else:
                wrapped_lines.extend(self._wrap_plain_text(draw, font, line, max_width))

        return wrapped_lines

    def _layout_text_groups(self, groups, max_width, min_font_size, max_font_size, font_config, max_lines=None):
        if not groups:
            return None

        measurement_draw = ImageDraw.Draw(Image.new("RGB", (max(max_width, 1), 10), (255, 255, 255)))
        min_font_size = max(8, min_font_size)
        max_font_size = max(min_font_size, max_font_size)
        fallback_layout = None

        for font_size in range(max_font_size, min_font_size - 1, -1):
            line_gap = max(6, int(font_size * 0.45))
            wrapped_lines = []

            for group in groups:
                if group.get("kind") == "image":
                    image_layout = self._prepare_signature_image(
                        group.get("path"),
                        max_width=max_width,
                        max_height=max(int(font_size * 3.2), 36),
                        scale_pct=group.get("scale", 100),
                        opacity_pct=group.get("opacity", 100),
                    )
                    if image_layout:
                        wrapped_lines.append(
                            {
                                "type": "image",
                                "image": image_layout["image"],
                                "width": image_layout["width"],
                                "height": image_layout["height"],
                                "offset": group.get("offset", (0, 0)),
                            }
                        )
                    continue

                segments = group.get("segments", [])
                separator = group.get("separator", "")
                wrap_mode = group.get("wrap_mode", "plain")
                font_role = group.get("font_role", "exif")
                sample_text = separator.join(segments)
                role_config = font_config.get(font_role, {})
                if isinstance(role_config, dict):
                    preset_name = role_config.get("preset")
                    scale_pct = int(role_config.get("scale_pct", 100) or 100)
                else:
                    preset_name = role_config
                    scale_pct = 100
                role_font_size = max(8, int(round(font_size * max(70, min(220, scale_pct)) / 100.0)))
                font = self._get_font(role_font_size, preset_name, sample_text=sample_text)

                if wrap_mode == "segments":
                    group_lines = self._wrap_segments(measurement_draw, font, segments, separator, max_width)
                else:
                    group_lines = []
                    for segment in segments:
                        group_lines.extend(self._wrap_plain_text(measurement_draw, font, segment, max_width))

                for line in group_lines:
                    wrapped_lines.append({"type": "text", "text": line, "font": font})

            if not wrapped_lines:
                continue

            line_widths = []
            line_heights = []
            line_fonts = []
            line_texts = []
            line_types = []
            line_images = []
            line_offsets = []
            for line in wrapped_lines:
                if line.get("type") == "image":
                    width = line["width"]
                    height = line["height"]
                    line_fonts.append(None)
                    line_texts.append("")
                    line_images.append(line["image"])
                    line_types.append("image")
                    line_offsets.append(line.get("offset", (0, 0)))
                else:
                    width, height = self._measure_text(measurement_draw, line["font"], line["text"])
                    line_fonts.append(line["font"])
                    line_texts.append(line["text"])
                    line_images.append(None)
                    line_types.append("text")
                    line_offsets.append((0, 0))
                line_widths.append(width)
                line_heights.append(height)

            total_height = sum(line_heights) + line_gap * max(0, len(wrapped_lines) - 1)
            layout = {
                "font_size": font_size,
                "line_gap": line_gap,
                "lines": line_texts,
                "line_types": line_types,
                "line_images": line_images,
                "line_offsets": line_offsets,
                "line_widths": line_widths,
                "line_heights": line_heights,
                "line_fonts": line_fonts,
                "total_height": total_height,
            }
            fallback_layout = layout

            if max_lines is None or len(wrapped_lines) <= max_lines:
                return layout

        return fallback_layout

    def _prepare_signature_image(self, image_path, max_width, max_height, scale_pct=100, opacity_pct=100):
        if not image_path or not os.path.exists(image_path):
            return None
        try:
            with Image.open(image_path) as signature:
                signature = signature.convert("RGBA")
                width, height = signature.size
                if width <= 0 or height <= 0:
                    return None
                scale_pct = max(20, min(200, int(scale_pct)))
                opacity_pct = max(0, min(100, int(opacity_pct)))
                scale = min(max_width / width, max_height / height, 1.0) * (scale_pct / 100.0)
                new_size = (
                    max(1, int(width * scale)),
                    max(1, int(height * scale)),
                )
                signature = signature.resize(new_size, Image.Resampling.LANCZOS)
                if opacity_pct < 100:
                    alpha = signature.getchannel("A")
                    alpha = alpha.point(lambda i: int(i * (opacity_pct / 100.0)))
                    signature.putalpha(alpha)
                return {
                    "image": signature,
                    "width": signature.size[0],
                    "height": signature.size[1],
                }
        except Exception:
            return None

    def _draw_text_block(self, canvas, layout, box, color, align="center", offset=(0, 0)):
        if not layout:
            return

        draw = ImageDraw.Draw(canvas)
        box_x, box_y, box_w, box_h = box
        total_height = layout["total_height"]
        max_line_width = max(layout["line_widths"]) if layout["line_widths"] else 0
        free_w = max(box_w - max_line_width, 0)
        free_h = max(box_h - total_height, 0)
        offset_x = max(-100, min(100, int(offset[0] if offset else 0)))
        offset_y = max(-100, min(100, int(offset[1] if offset else 0)))

        if align == "left":
            block_x = box_x
        elif align == "right":
            block_x = box_x + free_w
        else:
            block_x = box_x + free_w / 2

        block_y = box_y + free_h / 2
        block_x += free_w * (offset_x / 100.0)
        block_y += free_h * (offset_y / 100.0)
        block_x = min(max(block_x, box_x), box_x + free_w)
        block_y = min(max(block_y, box_y), box_y + free_h)
        y = block_y

        for index, line in enumerate(layout["lines"]):
            line_width = layout["line_widths"][index]
            line_height = layout["line_heights"][index]

            if align == "left":
                x = block_x
            elif align == "right":
                x = block_x + max(max_line_width - line_width, 0)
            else:
                x = block_x + max((max_line_width - line_width) / 2, 0)

            if layout.get("line_types", [])[index] == "image":
                image = layout["line_images"][index]
                if image:
                    line_offset = (layout.get("line_offsets") or [(0, 0)])[index]
                    image_free_w = max(box_w - line_width, 0)
                    image_shift_x = image_free_w * (max(-100, min(100, int(line_offset[0]))) / 100.0)
                    image_shift_y = line_height * (max(-100, min(100, int(line_offset[1]))) / 100.0)
                    paste_x = min(max(x + image_shift_x, box_x), box_x + max(box_w - line_width, 0))
                    paste_y = y + image_shift_y
                    canvas.paste(image, (int(paste_x), int(paste_y)), image)
            else:
                draw.text((x, y), line, font=layout["line_fonts"][index], fill=color)
            y += line_height + layout["line_gap"]

    def _paste_card_with_shadow(self, canvas, image, position, radius, shadow_blur):
        x, y = position
        base = canvas.convert("RGBA")

        mask = Image.new("L", image.size, 0)
        mask_draw = ImageDraw.Draw(mask)
        mask_draw.rounded_rectangle(
            [0, 0, image.size[0] - 1, image.size[1] - 1],
            radius=radius,
            fill=255,
        )

        shadow_layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
        shadow_alpha = mask.point(lambda a: int(a * 0.55))
        shadow = Image.new("RGBA", image.size, (0, 0, 0, 180))
        shadow.putalpha(shadow_alpha)
        shadow_layer.paste(shadow, (x, y + max(6, shadow_blur // 3)), shadow)
        shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(radius=shadow_blur))

        card_layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
        card_image = image.convert("RGBA")
        card_layer.paste(card_image, (x, y), mask)

        combined = Image.alpha_composite(base, shadow_layer)
        combined = Image.alpha_composite(combined, card_layer)
        return combined

    def _resolve_anchor_align(self, anchor, layout_mode, default_bottom="center"):
        if anchor == "left":
            return "left"
        if anchor == "right":
            return "right"
        if layout_mode in {"left", "right"}:
            return "left"
        return default_bottom

    def _resolve_text_layout_mode(self, img, portrait_text_layout):
        if img.size[1] <= img.size[0]:
            return "bottom"
        if portrait_text_layout == "auto":
            return "right"
        if portrait_text_layout in {"left", "right"}:
            return portrait_text_layout
        return "bottom"

    def _scale_px(self, value, scale_pct, minimum=0):
        return max(minimum, int(round(value * max(40, min(220, scale_pct)) / 100.0)))

    def _build_font_config(self, config, preset=None):
        preset = preset or STYLE_PRESETS.get(config.get("style_preset"), {})
        return {
            'exif': {
                'preset': config.get('exif_font') or preset.get('exif_font', DEFAULT_EXIF_FONT),
                'scale_pct': int(config.get('exif_text_scale', 125) or 125),
            },
            'signature': {
                'preset': config.get('signature_font') or preset.get('signature_font', DEFAULT_SIGNATURE_FONT),
                'scale_pct': int(config.get('signature_text_scale', 145) or 145),
            },
        }

    def _build_watermark_groups_from_config(self, config, exif_data):
        show_exif = config.get('show_exif', True)
        exif_fields = normalize_exif_fields(
            config.get('exif_fields'),
            fallback_to_default=config.get('exif_fields') is None,
        )
        return build_watermark_groups(
            exif_data,
            exif_fields if show_exif else [],
            config.get('custom_text', ''),
        )

    def build_watermark_layout_plan(self, img, config, text_groups, font_config=None, preset=None):
        preset = preset or STYLE_PRESETS.get(config.get("style_preset"), {})
        style = config.get('border_style') or preset.get('border_style', 'simple')
        font_config = font_config or self._build_font_config(config, preset)
        planners = {
            'simple': self._plan_simple_border_layout,
            'polaroid': self._plan_polaroid_border_layout,
            'film': self._plan_film_border_layout,
            'blurfill': self._plan_blur_fill_border_layout,
        }
        planner = planners.get(style, self._plan_simple_border_layout)
        return planner(img, text_groups, config, font_config)

    def render_layout_overlay(self, plan, text_color, offset=(0, 0)):
        text_box = plan.get("text_box") if plan else None
        layout = plan.get("layout") if plan else None
        if not text_box or not layout:
            return None
        _, _, box_w, box_h = text_box
        overlay = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 0))
        self._draw_text_block(
            overlay,
            layout,
            (0, 0, box_w, box_h),
            text_color,
            align=plan.get("align", "center"),
            offset=offset,
        )
        return overlay

    def _draw_layout_on_canvas(self, canvas, plan, text_color, offset=(0, 0)):
        text_box = plan.get("text_box")
        layout = plan.get("layout")
        if not text_box or not layout:
            return
        self._draw_text_block(
            canvas,
            layout,
            text_box,
            text_color,
            align=plan.get("align", "center"),
            offset=offset,
        )

    def _build_layout_plan(self, style, canvas_size, image_origin, text_box, layout, align, layout_mode, **meta):
        return {
            "style": style,
            "canvas_size": canvas_size,
            "image_origin": image_origin,
            "text_box": text_box if layout else None,
            "layout": layout,
            "align": align,
            "layout_mode": layout_mode,
            "meta": meta,
        }

    def _plan_simple_border_layout(self, img, text_groups, config, font_config):
        w, h = img.size
        border_scale = int(config.get('border_scale', 100) or 100)
        border_ratio = int(config.get('border_ratio', 100) or 100)
        text_gap = int(config.get('text_gap', 100) or 100)
        layout_mode = self._resolve_text_layout_mode(img, config.get('portrait_text_layout'))
        border_side = self._scale_px(max(int(w * 0.045), 24), border_scale, 16)
        border_top = self._scale_px(max(int(w * 0.04), 24), border_scale, 16)
        text_padding_x = max(int(w * 0.06), 28)
        text_padding_y = max(int(w * 0.035), 20)
        image_text_gap = self._scale_px(max(int(min(w, h) * 0.018), 8), text_gap, 0)

        if text_groups and layout_mode in {"left", "right"}:
            side_padding_x = self._scale_px(max(int(w * 0.035), 20), border_ratio, 14)
            layout, content_width = self._fit_side_layout(
                text_groups,
                available_height=h,
                min_content_width=max(int(w * 0.24), 120),
                max_content_width=max(int(w * 0.38), 180),
                min_font_size=max(12, int(w * 0.014)),
                max_font_size=max(18, int(w * 0.022)),
                font_config=font_config,
                max_lines=12,
            )
            side_panel_w = content_width + side_padding_x * 2 if layout else 0
            image_x = border_side + (side_panel_w if layout_mode == "left" else 0)
            text_box = None
            if layout:
                text_box = (
                    border_side + side_padding_x if layout_mode == "left" else image_x + w + side_padding_x,
                    border_top,
                    content_width,
                    h,
                )
            return self._build_layout_plan(
                "simple",
                (w + 2 * border_side + side_panel_w, h + border_top * 2),
                (image_x, border_top),
                text_box,
                layout,
                self._resolve_anchor_align(config.get("text_anchor"), layout_mode, default_bottom="left"),
                layout_mode,
            )

        new_w = w + 2 * border_side
        text_width = max(new_w - text_padding_x * 2, 120)
        layout = None
        border_bottom = self._scale_px(border_side, border_ratio, border_side)
        if text_groups:
            layout = self._layout_text_groups(
                text_groups,
                text_width,
                min_font_size=max(12, int(w * 0.016)),
                max_font_size=max(18, int(w * 0.03)),
                font_config=font_config,
                max_lines=8,
            )
            if layout:
                border_bottom = max(
                    border_bottom,
                    self._scale_px(layout["total_height"] + text_padding_y * 2 + image_text_gap, border_ratio, 24),
                )
        text_box = (
            text_padding_x,
            border_top + h + image_text_gap,
            new_w - text_padding_x * 2,
            max(border_bottom - image_text_gap, 1),
        ) if layout else None
        return self._build_layout_plan(
            "simple",
            (new_w, h + border_top + border_bottom),
            (border_side, border_top),
            text_box,
            layout,
            self._resolve_anchor_align(config.get("text_anchor"), layout_mode),
            layout_mode,
        )

    def _plan_polaroid_border_layout(self, img, text_groups, config, font_config):
        w, h = img.size
        border_scale = int(config.get('border_scale', 100) or 100)
        border_ratio = int(config.get('border_ratio', 100) or 100)
        text_gap = int(config.get('text_gap', 100) or 100)
        layout_mode = self._resolve_text_layout_mode(img, config.get('portrait_text_layout'))
        border_side = self._scale_px(max(int(w * 0.08), 28), border_scale, 18)
        border_top = self._scale_px(max(int(w * 0.08), 28), border_scale, 18)
        text_padding_x = max(int(w * 0.05), 24)
        text_padding_y = max(int(w * 0.045), 24)
        image_text_gap = self._scale_px(max(int(min(w, h) * 0.02), 10), text_gap, 0)

        if text_groups and layout_mode in {"left", "right"}:
            side_padding_x = self._scale_px(max(int(w * 0.04), 18), border_ratio, 14)
            layout, content_width = self._fit_side_layout(
                text_groups,
                available_height=h,
                min_content_width=max(int(w * 0.22), 120),
                max_content_width=max(int(w * 0.34), 180),
                min_font_size=max(12, int(w * 0.013)),
                max_font_size=max(18, int(w * 0.02)),
                font_config=font_config,
                max_lines=12,
            )
            side_panel_w = content_width + side_padding_x * 2 if layout else 0
            image_x = border_side + (side_panel_w if layout_mode == "left" else 0)
            text_box = None
            if layout:
                text_box = (
                    border_side + side_padding_x if layout_mode == "left" else image_x + w + side_padding_x,
                    border_top,
                    content_width,
                    h,
                )
            return self._build_layout_plan(
                "polaroid",
                (w + border_side * 2 + side_panel_w, h + border_top * 2),
                (image_x, border_top),
                text_box,
                layout,
                self._resolve_anchor_align(config.get("text_anchor"), layout_mode, default_bottom="left"),
                layout_mode,
            )

        layout = None
        border_bottom = self._scale_px(max(int(w * 0.26), 96), border_ratio, 54)
        if text_groups:
            layout = self._layout_text_groups(
                text_groups,
                max(w - text_padding_x * 2, 120),
                min_font_size=max(12, int(w * 0.015)),
                max_font_size=max(18, int(w * 0.025)),
                font_config=font_config,
                max_lines=8,
            )
            if layout:
                border_bottom = max(
                    border_bottom,
                    self._scale_px(layout["total_height"] + text_padding_y * 2 + image_text_gap + int(w * 0.04), border_ratio, 64),
                )
        text_box = (
            border_side + text_padding_x,
            border_top + h + text_padding_y + image_text_gap,
            w - text_padding_x * 2,
            max(border_bottom - text_padding_y * 2 - image_text_gap, 1),
        ) if layout else None
        return self._build_layout_plan(
            "polaroid",
            (w + 2 * border_side, h + border_top + border_bottom),
            (border_side, border_top),
            text_box,
            layout,
            self._resolve_anchor_align(config.get("text_anchor"), layout_mode, default_bottom="left"),
            layout_mode,
        )

    def _plan_film_border_layout(self, img, text_groups, config, font_config):
        w, h = img.size
        border_scale = int(config.get('border_scale', 100) or 100)
        border_ratio = int(config.get('border_ratio', 100) or 100)
        text_gap = int(config.get('text_gap', 100) or 100)
        layout_mode = self._resolve_text_layout_mode(img, config.get('portrait_text_layout'))
        hole_radius = max(int(w * 0.015), 6)
        hole_margin = max(int(w * 0.02), 12)
        hole_width = max(int(hole_radius * 1.4), 8)
        hole_height = max(int(hole_radius * 1.8), 12)
        hole_edge_gap = max(int(hole_radius * 0.7), 5)
        text_top_padding = max(int(min(w, h) * 0.018), 10)
        text_bottom_padding = max(int(min(w, h) * 0.016), 10)
        image_text_gap = self._scale_px(max(int(min(w, h) * 0.018), 10), text_gap, 0)
        border_h = self._scale_px(max(int(min(w, h) * 0.09), 42), border_scale, 28)

        if text_groups and layout_mode in {"left", "right"}:
            side_padding_x = self._scale_px(max(int(w * 0.035), 18), border_ratio, 14)
            layout, content_width = self._fit_side_layout(
                text_groups,
                available_height=h,
                min_content_width=max(int(w * 0.22), 120),
                max_content_width=max(int(w * 0.34), 180),
                min_font_size=max(11, int(w * 0.012)),
                max_font_size=max(16, int(w * 0.018)),
                font_config=font_config,
                max_lines=14,
            )
            side_panel_w = content_width + side_padding_x * 2 if layout else 0
            image_x = side_panel_w if layout_mode == "left" else 0
            text_box = None
            if layout:
                text_box = (
                    side_padding_x if layout_mode == "left" else image_x + w + side_padding_x,
                    border_h,
                    content_width,
                    h,
                )
            return self._build_layout_plan(
                "film",
                (w + side_panel_w, h + 2 * border_h),
                (image_x, border_h),
                text_box,
                layout,
                self._resolve_anchor_align(config.get("text_anchor"), layout_mode, default_bottom="left"),
                layout_mode,
                border_h=border_h,
                hole_radius=hole_radius,
                hole_width=hole_width,
                hole_height=hole_height,
                hole_edge_gap=hole_edge_gap,
            )

        layout = None
        if text_groups:
            layout = self._layout_text_groups(
                text_groups,
                max(w - hole_margin * 4, 120),
                min_font_size=max(11, int(w * 0.013)),
                max_font_size=max(16, int(w * 0.02)),
                font_config=font_config,
                max_lines=7,
            )
            if layout:
                border_h = max(
                    border_h,
                    layout["total_height"]
                    + text_top_padding
                    + text_bottom_padding
                    + image_text_gap
                    + hole_height
                    + hole_edge_gap * 2,
                )
        text_box = (
            hole_margin * 2,
            h + border_h + text_top_padding + image_text_gap,
            w - hole_margin * 4,
            max(border_h - text_top_padding - text_bottom_padding - (hole_height + hole_edge_gap * 2) - image_text_gap, 1),
        ) if layout else None
        return self._build_layout_plan(
            "film",
            (w, h + 2 * border_h),
            (0, border_h),
            text_box,
            layout,
            self._resolve_anchor_align(config.get("text_anchor"), layout_mode),
            layout_mode,
            border_h=border_h,
            hole_radius=hole_radius,
            hole_width=hole_width,
            hole_height=hole_height,
            hole_edge_gap=hole_edge_gap,
        )

    def _plan_blur_fill_border_layout(self, img, text_groups, config, font_config):
        w, h = img.size
        is_portrait = h > w
        border_scale = int(config.get('border_scale', 100) or 100)
        border_ratio = int(config.get('border_ratio', 100) or 100)
        text_gap = int(config.get('text_gap', 100) or 100)
        outer_pad_x = self._scale_px(max(int(w * 0.08), 36), border_scale, 18)
        outer_pad_top = self._scale_px(max(int(min(w, h) * 0.06), 28), border_scale, 14)
        outer_pad_bottom = self._scale_px(max(int(min(w, h) * 0.07), 32), border_ratio, 16)
        gap_after_image = self._scale_px(max(int(min(w, h) * 0.045), 18), text_gap, 0)
        text_pad_x = max(int(w * 0.08), 32)
        text_pad_y = max(int(min(w, h) * 0.03), 18)
        requested_corner_radius = int(config.get('blurfill_corner_radius', 18) or 0)
        corner_radius = max(0, min(requested_corner_radius, min(w, h) // 6))
        shadow_blur = max(int(min(w, h) * 0.035), 14)
        layout = self._layout_text_groups(
            text_groups,
            max(w - text_pad_x * 2, 140),
            min_font_size=max(14, int(min(w, h) * 0.02)),
            max_font_size=max(28, int(w * 0.04) if is_portrait else int(w * 0.028)),
            font_config=font_config,
            max_lines=10 if is_portrait else 8,
        ) if text_groups else None
        text_height = layout["total_height"] + text_pad_y * 2 if layout else 0
        text_box = (
            text_pad_x,
            outer_pad_top + h + gap_after_image,
            w + outer_pad_x * 2 - text_pad_x * 2,
            text_height,
        ) if layout else None
        return self._build_layout_plan(
            "blurfill",
            (w + outer_pad_x * 2, h + outer_pad_top + outer_pad_bottom + text_height + (gap_after_image if layout else 0)),
            (outer_pad_x, outer_pad_top),
            text_box,
            layout,
            self._resolve_anchor_align(config.get("text_anchor"), "bottom"),
            "bottom",
            corner_radius=corner_radius,
            shadow_blur=shadow_blur,
        )

    def _fit_side_layout(
        self,
        text_groups,
        available_height,
        min_content_width,
        max_content_width,
        min_font_size,
        max_font_size,
        font_config,
        max_lines=12,
    ):
        fallback_layout = None
        fallback_width = min_content_width
        step = max(18, int((max_content_width - min_content_width) / 4) or 18)

        widths = list(range(min_content_width, max_content_width + 1, step))
        if not widths or widths[-1] != max_content_width:
            widths.append(max_content_width)

        for content_width in widths:
            layout = self._layout_text_groups(
                text_groups,
                content_width,
                min_font_size=min_font_size,
                max_font_size=max_font_size,
                font_config=font_config,
                max_lines=max_lines,
            )
            if not layout:
                continue

            fallback_layout = layout
            fallback_width = content_width
            if layout["total_height"] <= available_height:
                return layout, content_width

        return fallback_layout, fallback_width

    def _add_simple_border(self, img, bg_color, text_color, layout_plan, render_watermark=True, text_offsets=(0, 0), border_opacity=100):
        bg_color = blend_rgb(bg_color, (255, 255, 255), border_opacity / 100.0)
        canvas = Image.new("RGB", layout_plan["canvas_size"], bg_color)
        canvas.paste(img, layout_plan["image_origin"])
        if render_watermark:
            self._draw_layout_on_canvas(canvas, layout_plan, text_color, text_offsets)
        return canvas

    def _add_polaroid_border(self, img, bg_color, text_color, layout_plan, render_watermark=True, text_offsets=(0, 0), border_opacity=100):
        bg_color = blend_rgb(bg_color, (255, 255, 255), border_opacity / 100.0)
        canvas = Image.new("RGB", layout_plan["canvas_size"], bg_color)
        canvas.paste(img, layout_plan["image_origin"])
        if render_watermark:
            self._draw_layout_on_canvas(canvas, layout_plan, text_color, text_offsets)
        return canvas

    def _add_film_border(self, img, text_color, layout_plan, render_watermark=True, text_offsets=(0, 0), border_color=(20, 20, 20), border_opacity=100):
        film_bg = blend_rgb(border_color, (20, 20, 20), border_opacity / 100.0)
        canvas_w, canvas_h = layout_plan["canvas_size"]
        image_x, image_y = layout_plan["image_origin"]
        meta = layout_plan["meta"]
        hole_radius = meta["hole_radius"]
        hole_width = meta["hole_width"]
        hole_height = meta["hole_height"]
        hole_edge_gap = meta["hole_edge_gap"]
        canvas = Image.new('RGB', (canvas_w, canvas_h), film_bg)
        canvas.paste(img, (image_x, image_y))
        draw = ImageDraw.Draw(canvas)

        num_holes = max(6, int(canvas_w / max(hole_radius * 4, 1)))
        for i in range(num_holes):
            x = int(i * (canvas_w / num_holes)) + hole_radius
            y1 = hole_edge_gap
            draw.rectangle([x, y1, x + hole_width, y1 + hole_height], fill=(220, 220, 220))
            y2 = canvas_h - hole_edge_gap - hole_height
            draw.rectangle([x, y2, x + hole_width, y2 + hole_height], fill=(220, 220, 220))

        if render_watermark:
            self._draw_layout_on_canvas(canvas, layout_plan, text_color, text_offsets)
        return canvas

    def _add_blur_fill_border(self, img, bg_color, text_color, layout_plan, render_watermark=True, text_offsets=(0, 0), border_opacity=100):
        w, h = img.size
        canvas_w, canvas_h = layout_plan["canvas_size"]
        image_x, image_y = layout_plan["image_origin"]
        corner_radius = layout_plan["meta"]["corner_radius"]
        shadow_blur = layout_plan["meta"]["shadow_blur"]

        background = img.resize((canvas_w, canvas_h), Image.Resampling.LANCZOS)
        background = background.filter(ImageFilter.GaussianBlur(radius=max(22, int(min(w, h) * 0.05))))
        tint = Image.new("RGB", (canvas_w, canvas_h), bg_color)
        background = Image.blend(background, tint, 0.04 + (max(0, min(100, border_opacity)) / 100.0) * 0.24)
        background = Image.blend(background, Image.new("RGB", (canvas_w, canvas_h), (8, 12, 18)), 0.2)

        canvas = background.convert("RGBA")
        canvas = self._paste_card_with_shadow(canvas, img, (image_x, image_y), corner_radius, shadow_blur)

        if render_watermark:
            self._draw_layout_on_canvas(canvas, layout_plan, text_color, text_offsets)
        return canvas.convert("RGB")

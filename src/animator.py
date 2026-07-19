"""Générateur d'animations 2D avec PIL + MoviePy.
Pas de dépendances système complexes - fonctionne partout.
"""
import os
import random
import math
from typing import List, Dict, Optional
from PIL import Image, ImageDraw, ImageFont
import numpy as np

from .config import Config
from .logger import Logger

OUTPUT_DIR = Config.OUTPUT_DIR

# Palettes de couleurs par format
PALETTES = {
    "facts": {
        "bg": (15, 15, 35),
        "primary": (233, 69, 96),
        "secondary": (15, 52, 96),
        "accent": (22, 199, 154),
        "text": (255, 255, 255),
        "dark": (10, 10, 25),
    },
    "quiz": {
        "bg": (26, 26, 46),
        "primary": (255, 215, 0),
        "secondary": (83, 52, 131),
        "accent": (0, 255, 136),
        "text": (255, 255, 255),
        "dark": (20, 20, 40),
    },
    "ranking": {
        "bg": (22, 33, 62),
        "primary": (233, 69, 96),
        "secondary": (15, 52, 96),
        "accent": (243, 156, 18),
        "text": (255, 255, 255),
        "dark": (15, 25, 50),
    },
    "news": {
        "bg": (26, 26, 26),
        "primary": (255, 0, 0),
        "secondary": (51, 51, 51),
        "accent": (255, 255, 255),
        "text": (255, 255, 255),
        "dark": (15, 15, 15),
    },
    "would_you_rather": {
        "bg": (45, 19, 44),
        "primary": (238, 69, 64),
        "secondary": (128, 19, 54),
        "accent": (199, 44, 65),
        "text": (255, 255, 255),
        "dark": (30, 10, 30),
    },
    "text_message": {
        "bg": (240, 240, 242),
        "primary": (0, 132, 255),
        "secondary": (60, 60, 65),
        "accent": (52, 199, 89),
        "text": (0, 0, 0),
        "dark": (200, 200, 205),
    },
    "epic_quiz": {
        "bg": (10, 10, 10),
        "primary": (255, 215, 0),
        "secondary": (255, 107, 53),
        "accent": (0, 255, 136),
        "text": (255, 255, 255),
        "dark": (5, 5, 5),
    },
}

VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
FPS = 30


def _get_font(size, bold=True):
    """Get a font, fallback to default if not found."""
    paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for path in paths:
        try:
            return ImageFont.truetype(path, size)
        except:
            pass
    return ImageFont.load_default()


def _wrap_text(draw, text, font, max_width):
    """Word-wrap text to fit within max_width."""
    words = text.split()
    if not words:
        return [""]
    lines, current = [], []
    for w in words:
        trial = ' '.join(current + [w])
        try:
            bbox = draw.textbbox((0, 0), trial, font=font)
            w_text = bbox[2] - bbox[0]
        except:
            w_text = len(trial) * size * 0.5
        if w_text > max_width and current:
            lines.append(' '.join(current))
            current = [w]
        else:
            current.append(w)
    if current:
        lines.append(' '.join(current))
    return lines


def _draw_text_centered(draw, text, font, y, width, fill=(255, 255, 255), shadow=(0, 0, 0)):
    """Draw text centered horizontally."""
    try:
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
    except:
        text_width = len(text) * font.size * 0.5
    x = (width - text_width) // 2
    if shadow:
        draw.text((x + 2, y + 2), text, font=font, fill=shadow)
    draw.text((x, y), text, font=font, fill=fill)
    return y + font.size + 10


def _draw_text_wrapped(draw, text, font, x, y, max_width, fill=(255, 255, 255), 
                        shadow=(0, 0, 0), line_spacing=1.4, align_center=True):
    """Draw wrapped text."""
    lines = _wrap_text(draw, text, font, max_width)
    line_height = int(font.size * line_spacing)
    for line in lines:
        try:
            bbox = draw.textbbox((0, 0), line, font=font)
            w = bbox[2] - bbox[0]
        except:
            w = len(line) * font.size * 0.5
        x_pos = x + (max_width - w) // 2 if align_center else x
        if shadow:
            draw.text((x_pos + 2, y + 2), line, font=font, fill=shadow)
        draw.text((x_pos, y), line, font=font, fill=fill)
        y += line_height
    return y


def _lerp_color(c1, c2, t):
    """Linear interpolation between two colors."""
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


class AnimatedFrameGenerator:
    """Génère des frames animées avec PIL pour créer des vidéos motion graphics."""

    @staticmethod
    def generate_facts_frames(title, facts, palette, duration=30):
        """Génère des frames pour un format 'facts' avec animations."""
        frames = []
        num_frames = int(duration * FPS)

        # Phase 1: Titre qui apparaît (0-2s)
        title_frames = int(2 * FPS)
        for i in range(title_frames):
            t = i / title_frames
            img = Image.new("RGB", (VIDEO_WIDTH, VIDEO_HEIGHT), color=palette["bg"])
            draw = ImageDraw.Draw(img)

            # Fond avec cercles décoratifs animés
            for j in range(5):
                angle = (i * 0.02 + j * 1.25) % (2 * math.pi)
                x = int(VIDEO_WIDTH // 2 + math.cos(angle) * 300)
                y = int(VIDEO_HEIGHT // 2 + math.sin(angle) * 400)
                r = int(50 + math.sin(i * 0.05 + j) * 30)
                color = _lerp_color(palette["primary"], palette["secondary"], (math.sin(i * 0.03 + j) + 1) / 2)
                draw.ellipse([x - r, y - r, x + r, y + r], fill=color + (30,))

            # Titre avec effet de scale
            scale = 0.5 + t * 0.7
            font_size = int(60 * scale)
            font = _get_font(font_size, bold=True)
            alpha = min(255, int(t * 300))
            y_pos = int(VIDEO_HEIGHT * 0.3 - t * 50)
            _draw_text_centered(draw, title, font, y_pos, VIDEO_WIDTH, 
                               fill=palette["primary"], shadow=(0, 0, 0))

            frames.append(np.array(img))

        # Phase 2: Facts qui défilent
        fact_duration = (duration - 4) / max(len(facts), 1)
        for fi, fact in enumerate(facts):
            fact_frames = int(fact_duration * FPS)
            for i in range(fact_frames):
                t = i / fact_frames
                img = Image.new("RGB", (VIDEO_WIDTH, VIDEO_HEIGHT), color=palette["bg"])
                draw = ImageDraw.Draw(img)

                # Cercles animés en fond
                for j in range(5):
                    angle = (fi * 2 + i * 0.02 + j * 1.25) % (2 * math.pi)
                    x = int(VIDEO_WIDTH // 2 + math.cos(angle) * 250)
                    y = int(VIDEO_HEIGHT // 2 + math.sin(angle) * 350)
                    r = int(40 + math.sin(i * 0.05 + j + fi) * 20)
                    color = _lerp_color(palette["secondary"], palette["accent"], (math.sin(i * 0.03 + j) + 1) / 2)
                    draw.ellipse([x - r, y - r, x + r, y + r], fill=color + (25,))

                # Titre réduit en haut
                font_title = _get_font(36, bold=True)
                _draw_text_centered(draw, title, font_title, 80, VIDEO_WIDTH, fill=palette["primary"])

                # Fact avec animation d'entrée
                enter_t = min(1, t * 3)
                x_offset = int((1 - enter_t) * VIDEO_WIDTH)
                font_fact = _get_font(42, bold=False)

                # Cercle indicateur
                circle_y = VIDEO_HEIGHT // 2 - 100
                draw.ellipse([VIDEO_WIDTH // 2 - 30, circle_y - 30, VIDEO_WIDTH // 2 + 30, circle_y + 30],
                           fill=palette["accent"], outline=palette["primary"], width=3)

                # Texte du fact
                _draw_text_wrapped(draw, fact, font_fact, 
                                  100 + x_offset, VIDEO_HEIGHT // 2, VIDEO_WIDTH - 200,
                                  fill=palette["text"], align_center=True)

                # Numéro du fact
                font_num = _get_font(28, bold=True)
                _draw_text_centered(draw, f"{fi + 1}/{len(facts)}", font_num, 
                                   VIDEO_HEIGHT - 150, VIDEO_WIDTH, fill=palette["accent"])

                frames.append(np.array(img))

        # Phase 3: Outro (2s)
        outro_frames = int(2 * FPS)
        for i in range(outro_frames):
            t = i / outro_frames
            img = Image.new("RGB", (VIDEO_WIDTH, VIDEO_HEIGHT), color=palette["bg"])
            draw = ImageDraw.Draw(img)

            # Pulse effect
            scale = 1.0 + math.sin(t * math.pi) * 0.1
            font = _get_font(int(48 * scale), bold=True)
            _draw_text_centered(draw, "LIKE & SUBSCRIBE!", font, 
                               VIDEO_HEIGHT // 2 - 50, VIDEO_WIDTH, fill=palette["primary"])

            font_small = _get_font(32, bold=False)
            _draw_text_centered(draw, "Comment your thoughts", font_small,
                               VIDEO_HEIGHT // 2 + 50, VIDEO_WIDTH, fill=palette["text"])

            frames.append(np.array(img))

        return frames

    @staticmethod
    def generate_quiz_frames(question, options, correct_index, explanation, palette, duration=30):
        """Génère des frames pour un quiz QCM."""
        frames = []

        # Phase 1: Question (0-3s)
        q_frames = int(3 * FPS)
        for i in range(q_frames):
            t = i / q_frames
            img = Image.new("RGB", (VIDEO_WIDTH, VIDEO_HEIGHT), color=palette["bg"])
            draw = ImageDraw.Draw(img)

            # Bandeau "QUIZ TIME"
            draw.rectangle([0, 0, VIDEO_WIDTH, 120], fill=palette["primary"])
            font_header = _get_font(44, bold=True)
            _draw_text_centered(draw, "🧠 QUIZ TIME", font_header, 35, VIDEO_WIDTH, fill=(255, 255, 255))

            # Question qui apparaît
            alpha = min(1, t * 2)
            font_q = _get_font(40, bold=True)
            y = 200
            _draw_text_wrapped(draw, question, font_q, 80, y, VIDEO_WIDTH - 160,
                              fill=palette["text"], align_center=True)

            frames.append(np.array(img))

        # Phase 2: Options qui apparaissent (3-6s)
        opt_frames = int(3 * FPS)
        for i in range(opt_frames):
            t = i / opt_frames
            img = Image.new("RGB", (VIDEO_WIDTH, VIDEO_HEIGHT), color=palette["bg"])
            draw = ImageDraw.Draw(img)

            draw.rectangle([0, 0, VIDEO_WIDTH, 120], fill=palette["primary"])
            font_header = _get_font(44, bold=True)
            _draw_text_centered(draw, "🧠 QUIZ TIME", font_header, 35, VIDEO_WIDTH, fill=(255, 255, 255))

            font_q = _get_font(36, bold=True)
            _draw_text_wrapped(draw, question, font_q, 80, 180, VIDEO_WIDTH - 160,
                              fill=palette["text"], align_center=True)

            # Options avec stagger
            labels = ["A", "B", "C", "D"]
            y_start = 500
            for j, opt in enumerate(options[:4]):
                stagger = min(1, max(0, (t - j * 0.15) * 4))
                if stagger > 0:
                    x_offset = int((1 - stagger) * 100)
                    y = y_start + j * 180

                    # Bulle d'option
                    draw.rounded_rectangle([100 + x_offset, y, VIDEO_WIDTH - 100 + x_offset, y + 140],
                                         radius=20, fill=palette["secondary"], outline=palette["primary"], width=2)

                    font_opt = _get_font(32, bold=False)
                    _draw_text_wrapped(draw, f"{labels[j]}. {opt}", font_opt,
                                      130 + x_offset, y + 30, VIDEO_WIDTH - 260,
                                      fill=palette["text"], align_center=False)

            frames.append(np.array(img))

        # Phase 3: Révélation (6-9s)
        reveal_frames = int(3 * FPS)
        for i in range(reveal_frames):
            t = i / reveal_frames
            img = Image.new("RGB", (VIDEO_WIDTH, VIDEO_HEIGHT), color=palette["bg"])
            draw = ImageDraw.Draw(img)

            draw.rectangle([0, 0, VIDEO_WIDTH, 120], fill=palette["primary"])
            font_header = _get_font(44, bold=True)
            _draw_text_centered(draw, "🧠 QUIZ TIME", font_header, 35, VIDEO_WIDTH, fill=(255, 255, 255))

            font_q = _get_font(32, bold=True)
            _draw_text_wrapped(draw, question, font_q, 80, 180, VIDEO_WIDTH - 160,
                              fill=palette["text"], align_center=True)

            labels = ["A", "B", "C", "D"]
            y_start = 500
            for j, opt in enumerate(options[:4]):
                y = y_start + j * 180
                is_correct = j == correct_index

                # Couleur selon correct/incorrect
                if is_correct:
                    bg_color = palette["accent"]
                    border_color = (0, 200, 100)
                    glow = int(math.sin(t * math.pi * 4) * 30)
                    bg_color = tuple(min(255, c + glow) for c in bg_color)
                else:
                    bg_color = palette["secondary"]
                    border_color = palette["primary"]

                draw.rounded_rectangle([100, y, VIDEO_WIDTH - 100, y + 140],
                                     radius=20, fill=bg_color, outline=border_color, width=3 if is_correct else 2)

                font_opt = _get_font(30, bold=is_correct)
                fill_color = (0, 0, 0) if is_correct else palette["text"]
                _draw_text_wrapped(draw, f"{labels[j]}. {opt}", font_opt,
                                  130, y + 30, VIDEO_WIDTH - 260,
                                  fill=fill_color, align_center=False)

            # "CORRECT!" qui apparaît
            if t > 0.3:
                correct_alpha = min(1, (t - 0.3) * 3)
                font_correct = _get_font(56, bold=True)
                _draw_text_centered(draw, "✓ CORRECT!", font_correct,
                                   VIDEO_HEIGHT - 250, VIDEO_WIDTH, fill=palette["accent"])

            frames.append(np.array(img))

        # Phase 4: Explication (9-12s) ou remplissage
        if explanation:
            exp_frames = int(3 * FPS)
            for i in range(exp_frames):
                t = i / exp_frames
                img = Image.new("RGB", (VIDEO_WIDTH, VIDEO_HEIGHT), color=palette["bg"])
                draw = ImageDraw.Draw(img)

                draw.rectangle([0, 0, VIDEO_WIDTH, 120], fill=palette["accent"])
                font_header = _get_font(40, bold=True)
                _draw_text_centered(draw, "✓ CORRECT ANSWER", font_header, 40, VIDEO_WIDTH, fill=(0, 0, 0))

                font_exp = _get_font(36, bold=False)
                _draw_text_wrapped(draw, explanation, font_exp, 100, VIDEO_HEIGHT // 2 - 100,
                                  VIDEO_WIDTH - 200, fill=palette["text"], align_center=True)

                frames.append(np.array(img))

        # Remplir jusqu'à la durée demandée
        while len(frames) < int(duration * FPS):
            frames.append(frames[-1] if frames else np.zeros((VIDEO_HEIGHT, VIDEO_WIDTH, 3), dtype=np.uint8))

        return frames[:int(duration * FPS)]

    @staticmethod
    def generate_ranking_frames(title, items, palette, duration=30):
        """Génère des frames pour un Top-N countdown."""
        frames = []
        n = len(items)
        item_duration = (duration - 3) / max(n, 1)

        # Intro (1.5s)
        intro_frames = int(1.5 * FPS)
        for i in range(intro_frames):
            t = i / intro_frames
            img = Image.new("RGB", (VIDEO_WIDTH, VIDEO_HEIGHT), color=palette["bg"])
            draw = ImageDraw.Draw(img)

            # Titre avec effet de scale
            scale = 0.8 + t * 0.4
            font = _get_font(int(52 * scale), bold=True)
            _draw_text_centered(draw, title, font, VIDEO_HEIGHT // 2 - 100, VIDEO_WIDTH, fill=palette["primary"])

            font_sub = _get_font(28, bold=False)
            _draw_text_centered(draw, f"Top {n} Countdown", font_sub, VIDEO_HEIGHT // 2 + 50, 
                               VIDEO_WIDTH, fill=palette["text"])

            frames.append(np.array(img))

        # Items countdown
        for idx, item in enumerate(items):
            rank = n - idx
            item_frames = int(item_duration * FPS)

            for i in range(item_frames):
                t = i / item_frames
                img = Image.new("RGB", (VIDEO_WIDTH, VIDEO_HEIGHT), color=palette["bg"])
                draw = ImageDraw.Draw(img)

                # Titre en haut
                font_title = _get_font(32, bold=True)
                _draw_text_centered(draw, title, font_title, 60, VIDEO_WIDTH, fill=palette["primary"])

                # Numéro de rang avec animation
                enter_t = min(1, t * 2)
                scale = 1.5 - enter_t * 0.3
                font_rank = _get_font(int(180 * scale), bold=True)

                # Couleur selon le rang
                if rank == 1:
                    color = (255, 215, 0)  # Or
                elif rank == 2:
                    color = (192, 192, 192)  # Argent
                elif rank == 3:
                    color = (205, 127, 50)  # Bronze
                else:
                    color = palette["primary"]

                y_rank = VIDEO_HEIGHT // 2 - 250
                _draw_text_centered(draw, f"#{rank}", font_rank, y_rank, VIDEO_WIDTH, fill=color)

                # Texte de l'item
                font_item = _get_font(40, bold=False)
                y_item = VIDEO_HEIGHT // 2 + 100
                _draw_text_wrapped(draw, item, font_item, 100, y_item, VIDEO_WIDTH - 200,
                                  fill=palette["text"], align_center=True)

                # Barre de progression
                bar_width = VIDEO_WIDTH - 200
                bar_height = 10
                bar_y = VIDEO_HEIGHT - 200
                filled = int(bar_width * (idx + t) / n)
                draw.rectangle([100, bar_y, 100 + bar_width, bar_y + bar_height], 
                             fill=palette["dark"], outline=palette["primary"], width=1)
                draw.rectangle([100, bar_y, 100 + filled, bar_y + bar_height], fill=palette["accent"])

                frames.append(np.array(img))

        # Outro (1.5s)
        outro_frames = int(1.5 * FPS)
        for i in range(outro_frames):
            t = i / outro_frames
            img = Image.new("RGB", (VIDEO_WIDTH, VIDEO_HEIGHT), color=palette["bg"])
            draw = ImageDraw.Draw(img)

            font = _get_font(48, bold=True)
            _draw_text_centered(draw, "AGREE WITH THE LIST?", font, VIDEO_HEIGHT // 2 - 50, 
                               VIDEO_WIDTH, fill=palette["primary"])

            font_sub = _get_font(32, bold=False)
            _draw_text_centered(draw, "Comment your ranking!", font_sub, VIDEO_HEIGHT // 2 + 50,
                               VIDEO_WIDTH, fill=palette["text"])

            frames.append(np.array(img))

        return frames

    @staticmethod
    def generate_news_frames(headline, body, palette, duration=30):
        """Génère des frames style Breaking News."""
        frames = []

        # Phase 1: Bandeau BREAKING NEWS (0-2s)
        banner_frames = int(2 * FPS)
        for i in range(banner_frames):
            t = i / banner_frames
            img = Image.new("RGB", (VIDEO_WIDTH, VIDEO_HEIGHT), color=palette["bg"])
            draw = ImageDraw.Draw(img)

            # Bandeau rouge animé
            banner_height = int(120 * t)
            draw.rectangle([0, 0, VIDEO_WIDTH, banner_height], fill=palette["primary"])

            if t > 0.5:
                font = _get_font(40, bold=True)
                _draw_text_centered(draw, "🚨 BREAKING NEWS", font, banner_height // 2 - 20,
                                   VIDEO_WIDTH, fill=(255, 255, 255))

            frames.append(np.array(img))

        # Phase 2: Headline (2-5s)
        headline_frames = int(3 * FPS)
        for i in range(headline_frames):
            t = i / headline_frames
            img = Image.new("RGB", (VIDEO_WIDTH, VIDEO_HEIGHT), color=palette["bg"])
            draw = ImageDraw.Draw(img)

            draw.rectangle([0, 0, VIDEO_WIDTH, 120], fill=palette["primary"])
            font_banner = _get_font(36, bold=True)
            _draw_text_centered(draw, "🚨 BREAKING NEWS", font_banner, 35, VIDEO_WIDTH, fill=(255, 255, 255))

            # Headline avec animation typewriter
            chars = int(len(headline) * min(1, t * 1.5))
            text = headline[:chars]
            font_h = _get_font(44, bold=True)
            _draw_text_wrapped(draw, text, font_h, 80, 200, VIDEO_WIDTH - 160,
                              fill=palette["text"], align_center=True)

            # Ligne clignotante
            if int(t * 10) % 2 == 0 and chars < len(headline):
                try:
                    bbox = draw.textbbox((0, 0), text, font=font_h)
                    w = bbox[2] - bbox[0]
                except:
                    w = len(text) * 20
                x = (VIDEO_WIDTH - w) // 2 + w
                draw.rectangle([x, 200, x + 5, 250], fill=palette["primary"])

            frames.append(np.array(img))

        # Phase 3: Body (5-10s)
        body_frames = int(5 * FPS)
        for i in range(body_frames):
            t = i / body_frames
            img = Image.new("RGB", (VIDEO_WIDTH, VIDEO_HEIGHT), color=palette["bg"])
            draw = ImageDraw.Draw(img)

            draw.rectangle([0, 0, VIDEO_WIDTH, 120], fill=palette["primary"])
            font_banner = _get_font(36, bold=True)
            _draw_text_centered(draw, "🚨 BREAKING NEWS", font_banner, 35, VIDEO_WIDTH, fill=(255, 255, 255))

            font_h = _get_font(38, bold=True)
            _draw_text_wrapped(draw, headline, font_h, 80, 180, VIDEO_WIDTH - 160,
                              fill=palette["text"], align_center=True)

            # Body qui apparaît
            body_alpha = min(1, (t - 0.2) * 2)
            if body_alpha > 0:
                font_b = _get_font(30, bold=False)
                _draw_text_wrapped(draw, body, font_b, 100, 450, VIDEO_WIDTH - 200,
                                  fill=palette["text"], align_center=True)

            # Ticker en bas
            ticker_text = "STAY TUNED FOR UPDATES • " * 5
            ticker_offset = int(t * 200) % 400
            font_ticker = _get_font(22, bold=False)
            draw.rectangle([0, VIDEO_HEIGHT - 80, VIDEO_WIDTH, VIDEO_HEIGHT], fill=palette["secondary"])
            _draw_text_centered(draw, ticker_text[ticker_offset:ticker_offset + 50], font_ticker,
                               VIDEO_HEIGHT - 55, VIDEO_WIDTH, fill=palette["accent"])

            frames.append(np.array(img))

        # Remplir le reste
        while len(frames) < int(duration * FPS):
            frames.append(frames[-1] if frames else np.zeros((VIDEO_HEIGHT, VIDEO_WIDTH, 3), dtype=np.uint8))

        return frames[:int(duration * FPS)]

    @staticmethod
    def generate_wyr_frames(option_a, option_b, palette, duration=30):
        """Génère des frames Would You Rather."""
        frames = []

        # Phase 1: Titre (0-2s)
        title_frames = int(2 * FPS)
        for i in range(title_frames):
            t = i / title_frames
            img = Image.new("RGB", (VIDEO_WIDTH, VIDEO_HEIGHT), color=palette["bg"])
            draw = ImageDraw.Draw(img)

            font = _get_font(52, bold=True)
            _draw_text_centered(draw, "🤔 WOULD YOU RATHER?", font, 
                               VIDEO_HEIGHT // 2 - 100, VIDEO_WIDTH, fill=palette["primary"])

            frames.append(np.array(img))

        # Phase 2: Options split screen (2-8s)
        split_frames = int(6 * FPS)
        for i in range(split_frames):
            t = i / split_frames
            img = Image.new("RGB", (VIDEO_WIDTH, VIDEO_HEIGHT), color=palette["bg"])
            draw = ImageDraw.Draw(img)

            # Demi-haut option A
            draw.rectangle([0, 0, VIDEO_WIDTH, VIDEO_HEIGHT // 2], fill=palette["secondary"])

            # Demi-bas option B
            draw.rectangle([0, VIDEO_HEIGHT // 2, VIDEO_WIDTH, VIDEO_HEIGHT], fill=palette["accent"])

            # Ligne de séparation
            draw.rectangle([0, VIDEO_HEIGHT // 2 - 5, VIDEO_WIDTH, VIDEO_HEIGHT // 2 + 5], 
                         fill=(255, 255, 255))

            # Option A
            font_a = _get_font(44, bold=True)
            _draw_text_centered(draw, "A", font_a, VIDEO_HEIGHT // 4 - 80, VIDEO_WIDTH, fill=(255, 255, 255))

            font_a_text = _get_font(32, bold=False)
            _draw_text_wrapped(draw, option_a, font_a_text, 100, VIDEO_HEIGHT // 4 + 20,
                              VIDEO_WIDTH - 200, fill=(255, 255, 255), align_center=True)

            # Option B
            font_b = _get_font(44, bold=True)
            _draw_text_centered(draw, "B", font_b, VIDEO_HEIGHT * 3 // 4 - 80, VIDEO_WIDTH, fill=(255, 255, 255))

            font_b_text = _get_font(32, bold=False)
            _draw_text_wrapped(draw, option_b, font_b_text, 100, VIDEO_HEIGHT * 3 // 4 + 20,
                              VIDEO_WIDTH - 200, fill=(255, 255, 255), align_center=True)

            # OR au centre
            font_or = _get_font(36, bold=True)
            _draw_text_centered(draw, "OR", font_or, VIDEO_HEIGHT // 2 - 25, VIDEO_WIDTH, 
                               fill=(255, 255, 255))

            frames.append(np.array(img))

        # Phase 3: CTA (8-10s)
        cta_frames = int(2 * FPS)
        for i in range(cta_frames):
            t = i / cta_frames
            img = Image.new("RGB", (VIDEO_WIDTH, VIDEO_HEIGHT), color=palette["bg"])
            draw = ImageDraw.Draw(img)

            font = _get_font(48, bold=True)
            _draw_text_centered(draw, "COMMENT YOUR CHOICE!", font,
                               VIDEO_HEIGHT // 2 - 50, VIDEO_WIDTH, fill=palette["primary"])

            font_sub = _get_font(30, bold=False)
            _draw_text_centered(draw, "A or B?", font_sub, VIDEO_HEIGHT // 2 + 50,
                               VIDEO_WIDTH, fill=palette["text"])

            frames.append(np.array(img))

        # Remplir
        while len(frames) < int(duration * FPS):
            frames.append(frames[-1] if frames else np.zeros((VIDEO_HEIGHT, VIDEO_WIDTH, 3), dtype=np.uint8))

        return frames[:int(duration * FPS)]

    @staticmethod
    def generate_text_message_frames(messages, palette, duration=30):
        """Génère des frames conversation SMS."""
        frames = []
        msg_duration = duration / max(len(messages), 1)

        for idx, msg in enumerate(messages):
            sender = msg.get("sender", "A")
            text = msg.get("text", "")
            is_a = sender == "A"

            msg_frames = int(msg_duration * FPS)
            for i in range(msg_frames):
                t = i / msg_frames
                img = Image.new("RGB", (VIDEO_WIDTH, VIDEO_HEIGHT), color=palette["bg"])
                draw = ImageDraw.Draw(img)

                # Header
                draw.rectangle([0, 0, VIDEO_WIDTH, 130], fill=palette["secondary"])
                font_header = _get_font(32, bold=True)
                _draw_text_centered(draw, "💬 NEW MESSAGES", font_header, 50, VIDEO_WIDTH, fill=(255, 255, 255))

                # Messages précédents visibles
                visible = messages[max(0, idx - 3):idx + 1]
                y = 180

                for v_idx, v_msg in enumerate(visible):
                    v_sender = v_msg.get("sender", "A")
                    v_text = v_msg.get("text", "")
                    v_is_a = v_sender == "A"

                    # Animation d'entrée pour le dernier message
                    if v_idx == len(visible) - 1:
                        enter_t = min(1, t * 3)
                        x_offset = int((1 - enter_t) * 200) if v_is_a else int((1 - enter_t) * -200)
                    else:
                        x_offset = 0

                    color = palette["primary"] if v_is_a else palette["secondary"]

                    # Bulle
                    bubble_w = min(700, VIDEO_WIDTH - 200)
                    bubble_h = 80
                    x = VIDEO_WIDTH - 80 - bubble_w + x_offset if v_is_a else 80 + x_offset

                    draw.rounded_rectangle([x, y, x + bubble_w, y + bubble_h], 
                                         radius=25, fill=color)

                    font_msg = _get_font(26, bold=False)
                    _draw_text_wrapped(draw, v_text, font_msg, x + 20, y + 15, bubble_w - 40,
                                      fill=(255, 255, 255), align_center=False)

                    y += bubble_h + 20

                frames.append(np.array(img))

        return frames

    @staticmethod
    def generate_epic_quiz_frames(title, rounds, language, palette, duration=30):
        """Génère des frames Epic Quiz 3 rounds."""
        frames = []
        round_duration = (duration - 4) / max(len(rounds), 1)

        # Intro (2s)
        intro_frames = int(2 * FPS)
        for i in range(intro_frames):
            t = i / intro_frames
            img = Image.new("RGB", (VIDEO_WIDTH, VIDEO_HEIGHT), color=palette["bg"])
            draw = ImageDraw.Draw(img)

            # Titre épique avec glow
            glow = int(math.sin(t * math.pi * 2) * 20)
            font = _get_font(48, bold=True)
            _draw_text_centered(draw, title, font, VIDEO_HEIGHT // 2 - 100, 
                               VIDEO_WIDTH, fill=tuple(min(255, c + glow) for c in palette["primary"]))

            font_sub = _get_font(28, bold=False)
            _draw_text_centered(draw, "3 ROUNDS • DIFFICULTY RISING", font_sub,
                               VIDEO_HEIGHT // 2 + 50, VIDEO_WIDTH, fill=palette["text"])

            frames.append(np.array(img))

        # Rounds
        for r_idx, r in enumerate(rounds):
            difficulty = r.get("difficulty", "medium")
            diff_colors = {
                "easy": (39, 174, 96),
                "medium": (230, 126, 34),
                "hard": (192, 57, 43),
            }
            diff_color = diff_colors.get(difficulty, palette["primary"])

            round_frames = int(round_duration * FPS)
            for i in range(round_frames):
                t = i / round_frames
                img = Image.new("RGB", (VIDEO_WIDTH, VIDEO_HEIGHT), color=palette["bg"])
                draw = ImageDraw.Draw(img)

                # Bandeau difficulté
                draw.rectangle([0, 0, VIDEO_WIDTH, 100], fill=diff_color)
                font_level = _get_font(32, bold=True)
                _draw_text_centered(draw, f"ROUND {r['round_num']} • {difficulty.upper()}", 
                                   font_level, 30, VIDEO_WIDTH, fill=(255, 255, 255))

                # Question
                font_q = _get_font(36, bold=True)
                _draw_text_wrapped(draw, r["question"], font_q, 80, 180,
                                  VIDEO_WIDTH - 160, fill=palette["text"], align_center=True)

                # Options si trivia
                if r.get("options"):
                    labels = ["A", "B", "C", "D"]
                    y_opt = 500
                    for j, opt in enumerate(r["options"][:4]):
                        draw.rounded_rectangle([100, y_opt, VIDEO_WIDTH - 100, y_opt + 120],
                                             radius=15, fill=palette["secondary"], 
                                             outline=palette["primary"], width=2)
                        font_opt = _get_font(28, bold=False)
                        _draw_text_wrapped(draw, f"{labels[j]}. {opt}", font_opt,
                                          130, y_opt + 25, VIDEO_WIDTH - 260,
                                          fill=palette["text"], align_center=False)
                        y_opt += 150

                # Compte à rebours
                if t > 0.7:
                    countdown_t = (t - 0.7) / 0.3
                    font_cd = _get_font(60, bold=True)
                    cd_text = "3..." if countdown_t < 0.33 else ("2..." if countdown_t < 0.66 else "1...")
                    _draw_text_centered(draw, cd_text, font_cd, VIDEO_HEIGHT - 200,
                                       VIDEO_WIDTH, fill=palette["primary"])

                frames.append(np.array(img))

            # Révélation (1s)
            reveal_frames = int(1 * FPS)
            for i in range(reveal_frames):
                t = i / reveal_frames
                img = Image.new("RGB", (VIDEO_WIDTH, VIDEO_HEIGHT), color=palette["bg"])
                draw = ImageDraw.Draw(img)

                draw.rectangle([0, 0, VIDEO_WIDTH, 100], fill=diff_color)
                font_level = _get_font(32, bold=True)
                _draw_text_centered(draw, f"ROUND {r['round_num']} • ANSWER", 
                                   font_level, 30, VIDEO_WIDTH, fill=(255, 255, 255))

                # Réponse
                font_ans = _get_font(44, bold=True)
                _draw_text_centered(draw, f"✓ {r['correct_answer']}", font_ans,
                                   VIDEO_HEIGHT // 2 - 50, VIDEO_WIDTH, fill=palette["accent"])

                if r.get("explanation"):
                    font_exp = _get_font(26, bold=False)
                    _draw_text_wrapped(draw, r["explanation"], font_exp, 100,
                                      VIDEO_HEIGHT // 2 + 80, VIDEO_WIDTH - 200,
                                      fill=palette["text"], align_center=True)

                frames.append(np.array(img))

        # Outro (2s)
        outro_frames = int(2 * FPS)
        for i in range(outro_frames):
            t = i / outro_frames
            img = Image.new("RGB", (VIDEO_WIDTH, VIDEO_HEIGHT), color=palette["bg"])
            draw = ImageDraw.Draw(img)

            font = _get_font(44, bold=True)
            _draw_text_centered(draw, "HOW MANY DID YOU GET?", font,
                               VIDEO_HEIGHT // 2 - 80, VIDEO_WIDTH, fill=palette["primary"])

            font_sub = _get_font(32, bold=False)
            _draw_text_centered(draw, "Comment your score!", font_sub,
                               VIDEO_HEIGHT // 2 + 50, VIDEO_WIDTH, fill=palette["text"])

            frames.append(np.array(img))

        return frames


class VideoAnimator:
    """Orchestrateur principal des animations 2D."""

    @staticmethod
    def create_animation(format_type: str, content: dict, language: str = "en",
                         output_path: str = None) -> Optional[str]:
        """Crée une animation et retourne le chemin vidéo."""
        if not output_path:
            output_path = os.path.join(OUTPUT_DIR, "animated_video.mp4")

        Config.ensure_dirs()
        palette = PALETTES.get(format_type, PALETTES["facts"])
        generator = AnimatedFrameGenerator()

        Logger.info(f"Generating {format_type} animation frames...")

        # Générer les frames
        if format_type == "facts":
            frames = generator.generate_facts_frames(
                title=content.get("title", "Did You Know?"),
                facts=content.get("facts", [content.get("narration", "")]),
                palette=palette
            )
        elif format_type == "quiz":
            frames = generator.generate_quiz_frames(
                question=content["question"],
                options=content["options"],
                correct_index=content["correct_index"],
                explanation=content.get("explanation", ""),
                palette=palette
            )
        elif format_type == "ranking":
            frames = generator.generate_ranking_frames(
                title=content["title"],
                items=content["items"],
                palette=palette
            )
        elif format_type == "news":
            frames = generator.generate_news_frames(
                headline=content["headline"],
                body=content["body"],
                palette=palette
            )
        elif format_type == "would_you_rather":
            frames = generator.generate_wyr_frames(
                option_a=content["option_a"],
                option_b=content["option_b"],
                palette=palette
            )
        elif format_type == "text_message":
            frames = generator.generate_text_message_frames(
                messages=content["messages"],
                palette=palette
            )
        elif format_type == "epic_quiz":
            frames = generator.generate_epic_quiz_frames(
                title=content["title"],
                rounds=content["rounds"],
                language=language,
                palette=palette
            )
        else:
            frames = generator.generate_facts_frames(
                title=content.get("topic", "Fact"),
                facts=[content.get("narration", "")],
                palette=palette
            )

        if not frames:
            Logger.error("No frames generated")
            return None

        # Créer la vidéo avec MoviePy
        Logger.info(f"Creating video from {len(frames)} frames...")
        try:
            from moviepy.editor import ImageSequenceClip

            clip = ImageSequenceClip(frames, fps=FPS)

            quality = Config.quality_settings()
            clip.write_videofile(
                output_path,
                fps=FPS,
                codec="libx264",
                bitrate=quality["bitrate"],
                threads=2,
                preset=quality["preset"],
                verbose=False,
                logger=None
            )
            clip.close()

            if os.path.exists(output_path) and os.path.getsize(output_path) > 1024:
                size = os.path.getsize(output_path) / (1024 * 1024)
                Logger.success(f"Animation video saved: {size:.2f} MB")
                return output_path

        except Exception as e:
            Logger.error(f"Error creating video: {e}")

        return None

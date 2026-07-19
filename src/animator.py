"""Générateur d'animations 2D motion graphics avec Manim.
Produit des vidéos style 'educational/faceless' viral sur YouTube Shorts.
"""
import os
import subprocess
import tempfile
import textwrap
from typing import List, Dict, Optional

from .config import Config
from .logger import Logger

OUTPUT_DIR = Config.OUTPUT_DIR

# Palettes de couleurs par format
PALETTES = {
    "facts": {
        "bg": "#0f0f23",
        "primary": "#e94560",
        "secondary": "#0f3460",
        "accent": "#16c79a",
        "text": "#ffffff",
    },
    "quiz": {
        "bg": "#1a1a2e",
        "primary": "#ffd700",
        "secondary": "#533483",
        "accent": "#00ff88",
        "text": "#ffffff",
    },
    "ranking": {
        "bg": "#16213e",
        "primary": "#e94560",
        "secondary": "#0f3460",
        "accent": "#f39c12",
        "text": "#ffffff",
    },
    "news": {
        "bg": "#1a1a1a",
        "primary": "#ff0000",
        "secondary": "#333333",
        "accent": "#ffffff",
        "text": "#ffffff",
    },
    "wyr": {
        "bg": "#2d132c",
        "primary": "#ee4540",
        "secondary": "#801336",
        "accent": "#c72c41",
        "text": "#ffffff",
    },
    "text_message": {
        "bg": "#f0f0f2",
        "primary": "#0084ff",
        "secondary": "#3c3c43",
        "accent": "#34c759",
        "text": "#000000",
    },
    "epic_quiz": {
        "bg": "#0a0a0a",
        "primary": "#ffd700",
        "secondary": "#ff6b35",
        "accent": "#00ff88",
        "text": "#ffffff",
    },
}


def _escape_string(s: str) -> str:
    """Escape une chaîne pour l'injection dans du code Python."""
    return s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


class ManimSceneGenerator:
    """Génère du code Manim pour différents formats de vidéo."""

    @staticmethod
    def generate_facts_scene(title: str, facts: List[str], palette: dict, duration: int = 30) -> str:
        """Scène 'Did You Know' avec texte cinétique."""
        facts_escaped = [_escape_string(f) for f in facts]
        facts_code = ', '.join(f'"{f}"' for f in facts_escaped)

        return f"""
from manim import *

class GeneratedScene(Scene):
    def construct(self):
        self.camera.background_color = "{palette['bg']}"

        # Titre principal animé
        title = Text("{title}", font_size=56, color="{palette['primary']}", weight=BOLD)
        title.scale(1.1)
        self.play(Write(title), run_time=1.2)
        self.wait(0.3)
        self.play(title.animate.to_edge(UP, buff=0.5).scale(0.6), run_time=0.8)

        # Facts avec animations
        facts = [{facts_code}]
        colors = ["{palette['primary']}", "{palette['secondary']}", "{palette['accent']}", "#e74c3c", "#3498db"]

        for i, fact in enumerate(facts):
            # Cercle décoratif
            circle = Circle(radius=0.25, color=colors[i % len(colors)])
            circle.set_fill(colors[i % len(colors)], opacity=0.3)

            # Texte du fact
            fact_text = Text(fact, font_size=32, color="{palette['text']}", line_spacing=1.2)
            fact_text.scale(0.85)

            # Groupe aligné
            group = VGroup(circle, fact_text)
            group.arrange(RIGHT, buff=0.4)
            group.move_to(ORIGIN)

            # Animation d'entrée
            self.play(
                FadeIn(circle, scale=0.3),
                Write(fact_text),
                run_time=1.2
            )
            self.wait(0.8)

            # Animation de sortie
            self.play(
                FadeOut(group, shift=UP * 0.5),
                run_time=0.4
            )

        # Outro CTA
        outro = Text("LIKE & SUBSCRIBE!", font_size=42, color="{palette['primary']}", weight=BOLD)
        self.play(ScaleInPlace(outro, 1.1), run_time=0.8)
        self.wait(0.5)
        self.play(FadeOut(outro), run_time=0.5)
"""

    @staticmethod
    def generate_quiz_scene(question: str, options: List[str], correct_index: int,
                           explanation: str, palette: dict, duration: int = 30) -> str:
        """Scène Quiz QCM avec révélation dramatique."""
        question_esc = _escape_string(question)
        options_esc = [_escape_string(o) for o in options]
        explanation_esc = _escape_string(explanation)
        options_code = ', '.join(f'"{o}"' for o in options_esc)

        return f"""
from manim import *

class GeneratedScene(Scene):
    def construct(self):
        self.camera.background_color = "{palette['bg']}"

        # Question
        q = Text("{question_esc}", font_size=38, color="{palette['text']}", weight=BOLD)
        q.scale(0.9)
        self.play(Write(q), run_time=1.5)
        self.wait(0.3)
        self.play(q.animate.to_edge(UP, buff=0.6), run_time=0.7)

        # Options
        options = [{options_code}]
        labels = ["A", "B", "C", "D"]
        option_objs = []

        for i, opt in enumerate(options):
            label = Text(labels[i], font_size=34, color="{palette['primary']}", weight=BOLD)
            text = Text(opt, font_size=30, color="{palette['text']}")
            row = VGroup(label, text).arrange(RIGHT, buff=0.4)
            option_objs.append(row)

        options_group = VGroup(*option_objs)
        options_group.arrange(DOWN, buff=0.35, aligned_edge=LEFT)
        options_group.shift(DOWN * 0.3)

        self.play(LaggedStart(*[FadeIn(o, shift=RIGHT) for o in option_objs], lag_ratio=0.25))
        self.wait(1.5)

        # Révélation de la bonne réponse
        correct = option_objs[{correct_index}]
        self.play(
            correct.animate.set_color("{palette['accent']}"),
            Indicate(correct, scale_factor=1.15),
            run_time=1.2
        )

        # Explication
        if "{explanation_esc}":
            exp = Text("{explanation_esc}", font_size=26, color="#aaaaaa")
            exp.to_edge(DOWN, buff=0.5)
            self.play(FadeIn(exp, shift=UP), run_time=0.8)
            self.wait(1)
"""

    @staticmethod
    def generate_ranking_scene(title: str, items: List[str], palette: dict, duration: int = 30) -> str:
        """Scène Top-N countdown avec compte à rebours."""
        title_esc = _escape_string(title)
        items_esc = [_escape_string(i) for i in items]
        items_code = ', '.join(f'"{i}"' for i in items_esc)
        n = len(items)

        return f"""
from manim import *

class GeneratedScene(Scene):
    def construct(self):
        self.camera.background_color = "{palette['bg']}"

        # Titre
        title = Text("{title_esc}", font_size=48, color="{palette['primary']}", weight=BOLD)
        self.play(Write(title), run_time=1)
        self.wait(0.3)
        self.play(title.animate.to_edge(UP, buff=0.5).scale(0.7), run_time=0.6)

        # Items countdown
        items = [{items_code}]
        colors = ["{palette['primary']}", "{palette['secondary']}", "{palette['accent']}", "#e74c3c", "#9b59b6"]

        for i, item in enumerate(items):
            rank = {n} - i
            color = colors[i % len(colors)]

            # Numéro de rang
            rank_num = Text(f"#{rank}", font_size=80, color=color, weight=BOLD)

            # Texte de l'item
            item_text = Text(item, font_size=36, color="{palette['text']}")

            # Groupe
            group = VGroup(rank_num, item_text)
            group.arrange(DOWN, buff=0.3)
            group.move_to(ORIGIN)

            # Animation d'entrée dramatique
            self.play(
                ScaleInPlace(rank_num, 1.3),
                FadeIn(item_text, shift=DOWN),
                run_time=1
            )
            self.wait(0.6)
            self.play(FadeOut(group, shift=LEFT), run_time=0.4)

        # Outro
        outro = Text("COMMENT YOUR THOUGHTS!", font_size=36, color="{palette['primary']}")
        self.play(Write(outro), run_time=0.8)
        self.wait(0.5)
"""

    @staticmethod
    def generate_news_scene(headline: str, body: str, palette: dict, duration: int = 30) -> str:
        """Scène Breaking News style journal télévisé."""
        headline_esc = _escape_string(headline)
        body_esc = _escape_string(body)

        return f"""
from manim import *

class GeneratedScene(Scene):
    def construct(self):
        self.camera.background_color = "{palette['bg']}"

        # Bandeau BREAKING NEWS
        banner = Rectangle(height=1.2, width=15, color="{palette['primary']}", fill_opacity=1)
        banner.set_fill("{palette['primary']}")
        banner.to_edge(UP, buff=0)

        banner_text = Text("BREAKING NEWS", font_size=40, color="{palette['text']}", weight=BOLD)
        banner_text.move_to(banner.get_center())

        self.play(FadeIn(banner), Write(banner_text), run_time=0.8)
        self.wait(0.3)

        # Headline
        headline = Text("{headline_esc}", font_size=42, color="{palette['primary']}", weight=BOLD)
        headline.scale(0.9)
        headline.move_to(UP * 1.5)
        self.play(Write(headline), run_time=1.2)

        # Ligne séparatrice
        line = Line(LEFT * 4, RIGHT * 4, color="{palette['primary']}")
        line.next_to(headline, DOWN, buff=0.3)
        self.play(Create(line), run_time=0.5)

        # Body
        body = Text("{body_esc}", font_size=30, color="{palette['text']}", line_spacing=1.3)
        body.scale(0.85)
        body.next_to(line, DOWN, buff=0.5)
        self.play(FadeIn(body, shift=DOWN), run_time=1)
        self.wait(2)

        # Ticker
        ticker = Text("STAY TUNED FOR UPDATES...", font_size=24, color="#aaaaaa")
        ticker.to_edge(DOWN, buff=0.3)
        self.play(Write(ticker), run_time=0.8)
        self.wait(1)
"""

    @staticmethod
    def generate_wyr_scene(option_a: str, option_b: str, palette: dict, duration: int = 30) -> str:
        """Scène Would You Rather avec écran partagé."""
        option_a_esc = _escape_string(option_a)
        option_b_esc = _escape_string(option_b)

        return f"""
from manim import *

class GeneratedScene(Scene):
    def construct(self):
        self.camera.background_color = "{palette['bg']}"

        # Titre
        title = Text("WOULD YOU RATHER...?", font_size=44, color="{palette['primary']}", weight=BOLD)
        self.play(Write(title), run_time=1)
        self.wait(0.3)
        self.play(title.animate.to_edge(UP, buff=0.5).scale(0.7), run_time=0.6)

        # Ligne de séparation
        line = Line(UP * 3, DOWN * 3, color="{palette['text']}")
        self.play(Create(line), run_time=0.5)

        # Option A (gauche)
        label_a = Text("A", font_size=60, color="{palette['primary']}", weight=BOLD)
        text_a = Text("{option_a_esc}", font_size=32, color="{palette['text']}", line_spacing=1.2)
        group_a = VGroup(label_a, text_a)
        group_a.arrange(DOWN, buff=0.3)
        group_a.move_to(LEFT * 2.5)

        # Option B (droite)
        label_b = Text("B", font_size=60, color="{palette['accent']}", weight=BOLD)
        text_b = Text("{option_b_esc}", font_size=32, color="{palette['text']}", line_spacing=1.2)
        group_b = VGroup(label_b, text_b)
        group_b.arrange(DOWN, buff=0.3)
        group_b.move_to(RIGHT * 2.5)

        # Animation
        self.play(
            FadeIn(group_a, shift=RIGHT),
            FadeIn(group_b, shift=LEFT),
            run_time=1
        )
        self.wait(1.5)

        # OR au centre
        or_text = Text("OR", font_size=36, color="{palette['primary']}", weight=BOLD)
        or_text.move_to(ORIGIN)
        self.play(ScaleInPlace(or_text, 1.2), run_time=0.5)
        self.wait(1)

        # CTA
        cta = Text("COMMENT YOUR CHOICE!", font_size=32, color="{palette['accent']}")
        cta.to_edge(DOWN, buff=0.5)
        self.play(FadeIn(cta), run_time=0.8)
        self.wait(1)
"""

    @staticmethod
    def generate_text_message_scene(messages: List[Dict], palette: dict, duration: int = 30) -> str:
        """Scène conversation SMS avec bulles progressives."""
        messages_code = ""
        for msg in messages:
            sender = msg.get("sender", "A")
            text = _escape_string(msg.get("text", ""))
            messages_code += f'            ("{sender}", "{text}"),\n'

        return f"""
from manim import *

class GeneratedScene(Scene):
    def construct(self):
        self.camera.background_color = "{palette['bg']}"

        # Header
        header = Rectangle(height=1, width=15, color="{palette['secondary']}", fill_opacity=1)
        header.set_fill("{palette['secondary']}")
        header.to_edge(UP, buff=0)

        header_text = Text("NEW MESSAGES", font_size=32, color="{palette['text']}")
        header_text.move_to(header.get_center())

        self.play(FadeIn(header), Write(header_text), run_time=0.6)

        # Messages
        messages = [
{messages_code}        ]

        bubble_a_color = "{palette['primary']}"
        bubble_b_color = "{palette['secondary']}"

        y_pos = 2.5
        for sender, text in messages:
            is_a = sender == "A"
            color = bubble_a_color if is_a else bubble_b_color

            msg_text = Text(text, font_size=26, color="{palette['text']}")
            msg_text.scale(0.8)

            # Bulle
            bubble = RoundedRectangle(
                height=msg_text.height + 0.4,
                width=msg_text.width + 0.6,
                corner_radius=0.2,
                color=color,
                fill_opacity=1
            )
            bubble.set_fill(color)

            x_pos = 3 if is_a else -3
            bubble.move_to([x_pos, y_pos, 0])
            msg_text.move_to(bubble.get_center())

            self.play(
                FadeIn(bubble),
                Write(msg_text),
                run_time=0.8
            )

            y_pos -= 1.2
            self.wait(0.3)

        self.wait(1)
"""

    @staticmethod
    def generate_epic_quiz_scene(title: str, rounds: List[Dict], language: str, 
                                  palette: dict, duration: int = 30) -> str:
        """Scène Epic Quiz 3 rounds avec difficulté croissante."""
        title_esc = _escape_string(title)

        rounds_code = ""
        for r in rounds:
            q = _escape_string(r["question"])
            ca = _escape_string(r["correct_answer"])
            exp = _escape_string(r.get("explanation", ""))
            diff = r.get("difficulty", "medium")
            rn = r["round_num"]

            diff_colors = {"easy": "#27ae60", "medium": "#e67e22", "hard": "#c0392b"}
            diff_color = diff_colors.get(diff, "#e67e22")

            options = r.get("options", [])
            if options:
                opts_esc = [_escape_string(o) for o in options]
                opts_code = ', '.join(f'"{o}"' for o in opts_esc)
                has_options = "True"
            else:
                opts_code = ""
                has_options = "False"

            rounds_code += f"""
        # Round {rn}
        round_title = Text(f"LEVEL {rn} - {diff.upper()}", font_size=36, color="{diff_color}", weight=BOLD)
        self.play(Write(round_title), run_time=0.8)
        self.wait(0.2)
        self.play(round_title.animate.to_edge(UP, buff=0.5).scale(0.6), run_time=0.5)

        question = Text("{q}", font_size=38, color="{palette['text']}", weight=BOLD)
        question.scale(0.85)
        self.play(Write(question), run_time=1.2)

        if {has_options}:
            options = [{opts_code}]
            labels = ["A", "B", "C", "D"]
            opt_objs = []
            for i, opt in enumerate(options):
                label = Text(labels[i], font_size=28, color="{palette['primary']}")
                text = Text(opt, font_size=26, color="{palette['text']}")
                row = VGroup(label, text).arrange(RIGHT, buff=0.3)
                opt_objs.append(row)
            opts_group = VGroup(*opt_objs)
            opts_group.arrange(DOWN, buff=0.25, aligned_edge=LEFT)
            opts_group.shift(DOWN * 0.5)
            self.play(LaggedStart(*[FadeIn(o) for o in opt_objs], lag_ratio=0.2))
            self.wait(1)

        self.wait(0.5)
        self.play(FadeOut(question), FadeOut(opts_group) if {has_options} else FadeOut(question), run_time=0.4)

        # Révélation
        reveal = Text("3... 2... 1...", font_size=32, color="{palette['primary']}")
        self.play(Write(reveal), run_time=0.8)
        self.wait(0.3)
        self.play(FadeOut(reveal), run_time=0.3)

        answer = Text(f"ANSWER: {ca}", font_size=36, color="{palette['accent']}", weight=BOLD)
        self.play(ScaleInPlace(answer, 1.1), run_time=0.8)
        self.wait(0.5)

        if "{exp}":
            exp_text = Text("{exp}", font_size=24, color="#aaaaaa")
            exp_text.next_to(answer, DOWN, buff=0.3)
            self.play(FadeIn(exp_text), run_time=0.5)
            self.wait(0.5)

        self.play(FadeOut(answer), FadeOut(exp_text) if "{exp}" else FadeOut(answer), run_time=0.4)
        self.wait(0.2)
"""

        return f"""
from manim import *

class GeneratedScene(Scene):
    def construct(self):
        self.camera.background_color = "{palette['bg']}"

        # Titre épique
        title = Text("{title_esc}", font_size=50, color="{palette['primary']}", weight=BOLD)
        self.play(Write(title), run_time=1.2)
        self.wait(0.3)
        self.play(title.animate.to_edge(UP, buff=0.4).scale(0.6), run_time=0.7)

        # Sous-titre
        subtitle = Text("3 ROUNDS - DIFFICULTY RISING", font_size=28, color="#aaaaaa")
        subtitle.next_to(title, DOWN, buff=0.2)
        self.play(FadeIn(subtitle), run_time=0.6)
        self.wait(0.3)
        self.play(FadeOut(subtitle), run_time=0.3)

{rounds_code}

        # Outro
        outro = Text("HOW MANY DID YOU GET RIGHT?", font_size=36, color="{palette['primary']}", weight=BOLD)
        self.play(Write(outro), run_time=0.8)
        self.wait(0.3)

        cta = Text("COMMENT YOUR SCORE!", font_size=30, color="{palette['accent']}")
        cta.next_to(outro, DOWN, buff=0.3)
        self.play(FadeIn(cta), run_time=0.6)
        self.wait(1)
"""


class VideoAnimator:
    """Orchestrateur principal des animations 2D motion graphics."""

    @staticmethod
    def create_animation(format_type: str, content: dict, language: str = "en",
                         output_path: str = None) -> Optional[str]:
        """Crée une animation selon le format et retourne le chemin vidéo."""
        if not output_path:
            output_path = os.path.join(OUTPUT_DIR, "animated_video.mp4")

        Config.ensure_dirs()
        palette = PALETTES.get(format_type, PALETTES["facts"])
        generator = ManimSceneGenerator()

        # Générer le code de la scène
        if format_type == "facts":
            scene_code = generator.generate_facts_scene(
                title=content.get("title", "Did You Know?"),
                facts=content.get("facts", [content.get("narration", "")]),
                palette=palette
            )
        elif format_type == "quiz":
            scene_code = generator.generate_quiz_scene(
                question=content["question"],
                options=content["options"],
                correct_index=content["correct_index"],
                explanation=content.get("explanation", ""),
                palette=palette
            )
        elif format_type == "ranking":
            scene_code = generator.generate_ranking_scene(
                title=content["title"],
                items=content["items"],
                palette=palette
            )
        elif format_type == "news":
            scene_code = generator.generate_news_scene(
                headline=content["headline"],
                body=content["body"],
                palette=palette
            )
        elif format_type == "would_you_rather":
            scene_code = generator.generate_wyr_scene(
                option_a=content["option_a"],
                option_b=content["option_b"],
                palette=palette
            )
        elif format_type == "text_message":
            scene_code = generator.generate_text_message_scene(
                messages=content["messages"],
                palette=palette
            )
        elif format_type == "epic_quiz":
            scene_code = generator.generate_epic_quiz_scene(
                title=content["title"],
                rounds=content["rounds"],
                language=language,
                palette=palette
            )
        else:
            scene_code = generator.generate_facts_scene(
                title=content.get("topic", "Fact"),
                facts=[content.get("narration", "")],
                palette=palette
            )

        # Rendu Manim
        return VideoAnimator._render_manim(scene_code, output_path)

    @staticmethod
    def _render_manim(scene_code: str, output_path: str) -> Optional[str]:
        """Rend une scène Manim en vidéo MP4."""
        with tempfile.TemporaryDirectory() as tmpdir:
            scene_file = os.path.join(tmpdir, "scene.py")
            with open(scene_file, "w", encoding="utf-8") as f:
                f.write(scene_code)

            Logger.info("Rendering Manim animation (this may take a few minutes)...")

            # Rendu Manim en qualité médium (rapide)
            cmd = [
                "manim", "-pql",
                "--media_dir", tmpdir,
                scene_file,
                "GeneratedScene"
            ]

            try:
                result = subprocess.run(
                    cmd, capture_output=True, text=True, timeout=600
                )

                if result.returncode != 0:
                    Logger.error(f"Manim render failed: {result.stderr[:500]}")
                    return None

                # Trouver le fichier vidéo généré
                video_base = os.path.join(tmpdir, "videos", "scene")
                for root, dirs, files in os.walk(video_base):
                    for f in files:
                        if f.endswith(".mp4"):
                            src = os.path.join(root, f)
                            import shutil
                            shutil.copy2(src, output_path)
                            Logger.success(f"Animation rendered: {output_path}")
                            return output_path

            except subprocess.TimeoutExpired:
                Logger.error("Manim render timed out (>10 min)")
            except Exception as e:
                Logger.error(f"Manim render error: {e}")

        return None

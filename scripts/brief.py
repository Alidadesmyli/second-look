"""Rebuild the two-page research note from the saved analysis outputs."""
import csv
import json
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
OUTPUT = ROOT / "output" / "pdf" / "Second-Look.pdf"
W, H = A4
LEFT, RIGHT = 42, W - 42
WIDTH = RIGHT - LEFT
INK, MUTED, GREEN = "#162F2A", "#445D56", "#076855"
RUST, RULE, TRACK = "#B75325", "#CBD9D2", "#EBF1ED"
LABELS = (("pandalm", "PandaLM"), ("mt_bench", "MT-Bench"))


def load(name):
    return json.loads((RESULTS / (name + ".json")).read_text())


def capture(dataset):
    with (RESULTS / f"{dataset}_curve.csv").open(newline="") as file:
        rows = csv.DictReader(file)
        return next(float(r["capture_pct"]) for r in rows
                    if r["policy"] == "swap" and int(r["budget_pct"]) == 10)


def fonts():
    folder = Path("/System/Library/Fonts/Supplemental")
    for key, name in (("Serif", "Georgia"), ("Brand", "Georgia Bold"),
                      ("Body", "Arial"), ("Strong", "Arial Bold")):
        pdfmetrics.registerFont(TTFont(key, str(folder / f"{name}.ttf")))


class Brief:
    """Positions are measured in points below the top edge of the page."""

    def __init__(self):
        self.summary = load("summary")
        self.inputs = load("inputs")
        self.parts = load("diagnostic")
        self.pdf = Canvas(str(OUTPUT), pagesize=A4, invariant=1, pageCompression=1)
        self.pdf.setTitle("Second Look | Which AI grades deserve a second look?")
        self.pdf.setAuthor("")
        self.pdf.setSubject("Human review of pairwise LLM judgments at 10% capacity")

    def label(self, x, y, text, size=10.5, font="Body", color=INK, align="left"):
        self.pdf.setFont(font, size)
        self.pdf.setFillColor(HexColor(color))
        writer = {"left": self.pdf.drawString, "right": self.pdf.drawRightString,
                  "center": self.pdf.drawCentredString}[align]
        writer(x, H - y, text)

    def block(self, y, text, size=11, leading=15, color=INK, end=None):
        for line in simpleSplit(text, "Body", size, WIDTH):
            self.label(LEFT, y, line, size, "Body", color)
            y += leading
        if end is not None and y - leading > end:
            raise ValueError(f"Text extends past {end}pt on page {self.pdf.getPageNumber()}")

    def rule(self, y, start=LEFT, stop=RIGHT, color=RULE, width=.6):
        self.pdf.setStrokeColor(HexColor(color))
        self.pdf.setLineWidth(width)
        self.pdf.line(start, H - y, stop, H - y)

    def linked(self, x, y, text, url):
        size = 9.5
        width = pdfmetrics.stringWidth(text, "Body", size)
        self.label(x, y, text, size, "Body", GREEN)
        self.rule(y + 1.8, x, x + width, GREEN, .4)
        self.pdf.linkURL(url, (x, H - y - 3, x + width, H - y + size), relative=0)
        return x + width

    def frame(self, page, title):
        c = self.pdf
        for x, y, color in [(LEFT, 29, GREEN), (LEFT + 8, 35, RUST)]:
            c.setFillColor(HexColor(color))
            c.roundRect(x, H - y - 12, 16, 12, 2, stroke=0, fill=1)
        c.setFillColor(HexColor(INK))
        c.rect(LEFT + 8, H - 41, 8, 6, stroke=0, fill=1)
        self.label(LEFT + 32, 44, "Second Look", 15, "Brand")
        self.label(RIGHT, 43, "LLM EVALUATION    /    RESEARCH NOTE", 9, "Strong", GREEN, "right")
        self.rule(59)
        size = min(28, WIDTH / pdfmetrics.stringWidth(title, "Serif", 1))
        self.label(LEFT, 105, title, size, "Serif")
        self.rule(787)
        self.label(LEFT, 808, "Human review of pairwise judgments   /   PandaLM and MT-Bench", 9.2, "Body", MUTED)
        self.label(RIGHT, 808, f"{page}   /   2", 9.5, "Strong", GREEN, "right")

    def chart(self):
        self.label(LEFT, 206, "Disagreements found per 100 human reviews", 17.5, "Serif")
        self.label(LEFT, 232, "Review priority", 10, "Strong", MUTED)
        policies = (
            ("second", "Another judge", GREEN),
            ("swap", "Reverse order", RUST),
            ("confidence", "Low confidence", "#4A6982"),
            ("random", "Random sample", "#7D8D86"),
        )
        self.rule(241)
        for i, (_, name, _) in enumerate(policies):
            self.label(LEFT, 263 + 27*i, name, 10.5, "Body")
        for k, (key, name) in enumerate(LABELS):
            x = LEFT + 123 + k*201
            width = 142
            self.label(x, 232, name, 11, "Strong")
            phase = "Primary" if k == 0 else "Replication"
            self.label(x + 185, 232, phase, 9.5, "Body", MUTED, "right")
            for i, (policy, _, color) in enumerate(policies):
                y, value = 263 + 27*i, self.summary[key][policy]
                for bar_width, shade in [(width, TRACK), (width * value / 100, color)]:
                    self.pdf.setFillColor(HexColor(shade))
                    self.pdf.rect(x, H - y - 1, bar_width, 10, fill=1, stroke=0)
                self.label(x + 185, y, f"{value:.2f}", 10.4, "Strong", INK, "right")
            for tick in (0, 50, 100):
                self.label(x + width*tick/100, 362, str(tick), 8.5, "Body", MUTED, "center")
        self.block(385, "The first two strategies use two AI judgments per case. Low confidence and random "
                   "selection use one. The human review budget stays at 10% for all four strategies.",
                   10, 13, MUTED, end=412)

    def intervals(self):
        self.label(LEFT, 446, "Another judge minus reverse order", 17.5, "Serif")
        self.label(LEFT, 467, "Difference per 100 reviews. Negative values favour reversing the answer order.",
                   10.5, "Body", MUTED)
        x0, width = LEFT + 104, 210

        def place(value):
            return x0 + (value + 6) * width / 9

        for tick in (-6, -3, 0, 3):
            x = place(tick)
            self.pdf.setStrokeColor(HexColor(MUTED if tick == 0 else RULE))
            self.pdf.setLineWidth(.9 if tick == 0 else .5)
            self.pdf.line(x, H - 489, x, H - 539)
            self.label(x, 552, f"{tick:+d}" if tick else "0", 8.5, "Body", MUTED, "center")
        self.label(RIGHT - 120, 487, "Gap", 9, "Strong", MUTED, "right")
        self.label(RIGHT, 487, "95% interval", 9, "Strong", MUTED, "right")
        for i, (key, name) in enumerate(LABELS):
            row = self.summary[key]["contrast"]
            low, high = row["interval"]
            y = 502 + i*26
            self.label(LEFT, y + 3.5, name, 10.5, "Strong")
            self.rule(y, place(low), place(high), GREEN, 2)
            self.pdf.setFillColor(HexColor(GREEN))
            self.pdf.circle(place(row["gap"]), H - y, 4.3, fill=1, stroke=0)
            self.label(RIGHT - 120, y + 3.5, f"{row['gap']:+.2f}", 10.5, "Strong", INK, "right")
            self.label(RIGHT, y + 3.5, f"{low:+.2f} to {high:+.2f}", 10.5, "Body", INK, "right")

    def first(self):
        self.frame(1, "Which AI grades deserve a second look?")
        a, b = self.summary["pandalm"], self.summary["mt_bench"]
        self.block(134, f"When people can check just 10% of grades, asking another AI judge and reversing "
                   f"the answer order each find about {a['swap']:.0f} disagreements per 100 reviews on PandaLM. "
                   f"On MT-Bench, reversing the order finds {abs(b['contrast']['gap']):.1f} more per 100 reviews.",
                   12.5, 17, end=174)
        self.chart()
        self.intervals()
        self.block(579, f"The PandaLM interval includes zero. Individual judges also differ. A second judge "
                   f"outperformed reversal for {a['wins']} of {self.inputs['pandalm']['judges']} original judges "
                   f"on PandaLM and {b['wins']} of {self.inputs['mt_bench']['judges']} on MT-Bench, averaging over partners.",
                   10.8, 14.5, end=610)
        self.rule(629)
        self.label(LEFT, 657, "What the review team sees", 17.5, "Serif")
        self.block(680, "An AI judge picks answer A, answer B or a tie. A disagreement occurs when that first "
                   "grade differs from the human vote. Prioritise cases where a second judge disagrees, or "
                   "where the first judge changes its choice after seeing the answers in reverse order. "
                   "Match answers back to their original identities before comparing grades.",
                   10.8, 14.5, end=725)
        self.block(747, f"Even with reversal, checking one grade in ten finds just {capture('pandalm'):.1f}% of "
                   f"all disagreements on PandaLM and {capture('mt_bench'):.1f}% on MT-Bench. Most disagreements "
                   "still go unreviewed.", 10.8, 14.5, GREEN, end=776)
        self.pdf.showPage()

    def table(self, y, titles, rows, offsets):
        for i, title in enumerate(titles):
            self.label(LEFT + offsets[i], y, title, 9.4, "Strong", MUTED, "right" if i else "left")
        self.rule(y + 8)
        for index, row in enumerate(rows):
            baseline = y + 26 + index*25
            for i, field in enumerate(row):
                self.label(LEFT + offsets[i], baseline, field, 10.5,
                           "Body" if i else "Strong", INK, "right" if i else "left")
            self.rule(baseline + 8)

    def second(self):
        self.frame(2, "Human ties change the comparison")
        a, b = self.inputs["pandalm"], self.inputs["mt_bench"]
        gaps = {key: row["decisive"]["second"] - row["decisive"]["swap"]
                for key, row in self.summary.items()}
        self.block(134, f"People voted for a tie in {a['human_ties']} of {a['records']:,} PandaLM comparisons "
                   f"and {b['human_ties']} of {b['records']:,} MT-Bench comparisons. Two checks separate how "
                   "ties contributed to the original result from what happens when the queues change.",
                   12, 16.5, end=169)
        self.label(LEFT, 202, "Keep the original review queues", 17.5, "Serif")
        self.block(224, "This post hoc check splits the original gap by human vote. Each entry counts the "
                   "extra disagreements found by another judge compared with reversal per 100 total reviews. "
                   "The two contributions sum to the gap before rounding.", 10.8, 14.5, end=254)
        rows = []
        for key, name in LABELS:
            row = self.parts[key]
            rows.append((name, f"{row['human_decisive']['gap']:+.2f}", f"{row['human_tie']['gap']:+.2f}",
                         f"{self.summary[key]['contrast']['gap']:+.2f}"))
        self.table(278, ("Benchmark", "Human picked A or B", "Human voted tie", "Total gap"),
                   rows, (0, 244, 395, WIDTH))
        mt = self.parts["mt_bench"]
        self.block(366, f"On MT-Bench, reversal found {abs(mt['human_tie']['gap']):.2f} more disagreements "
                   f"on human ties per 100 reviews. That outweighed the {mt['human_decisive']['gap']:.2f} "
                   "advantage for another judge on decisive votes.", 10.8, 14.5, GREEN, end=395)
        self.label(LEFT, 421, "Rebuild the queues without ties", 17.5, "Serif")
        self.block(444, f"The planned sensitivity check kept only cases where humans chose A or B. "
                   f"After resetting capacity to 10% of those cases, the gap was {gaps['pandalm']:+.2f} on "
                   f"PandaLM and {gaps['mt_bench']:+.2f} on MT-Bench. This check uses human labels to define "
                   "a subset and cannot serve as a screening rule.", 10.8, 14.5, end=488)
        self.label(LEFT, 513, "Study design and limits", 17.5, "Serif")
        rows = []
        for key, name in LABELS:
            info, result = self.inputs[key], self.summary[key]
            rows.append((name, f"{info['groups']:,}", f"{info['missing_rows']:,} of {info['expected_rows']:,}",
                         f"{result['min_n']:,} to {result['max_n']:,}"))
        self.table(537, ("Benchmark", "Prompt groups", "Missing AI grades", "Eligible cases per pair"),
                   rows, (0, 195, 335, WIDTH))
        self.block(626, f"Each of the {self.summary['pandalm']['pairs']} ordered pairs of {a['judges']} judges "
                   "gets equal weight. Within a pair, all strategies use the same complete cases. Missing "
                   "grades and unusable labels can bias the sample. We average over random choices among "
                   "equally ranked cases, including fractional places at the cutoff.", 10.6, 14, end=669)
        self.block(691, "The approximate 95% jackknife intervals omit one prompt group at a time and hold "
                   "judges fixed. They assume independent prompt groups and do not cover new judges or "
                   "repeat runs. A change after reversal may reflect run variation. Disagreeing with a "
                   "human preference does not establish a factual error.", 10.6, 14, end=734)
        x = self.linked(LEFT, 764, "Zesheng Cai et al., DIAL (2026)", "https://arxiv.org/abs/2609.31215")
        x = self.linked(x + 17, 764, "CSML/DIAL data", "https://huggingface.co/datasets/CSML/DIAL")
        self.label(x + 7, 764, "(CC BY-NC 4.0)", 9.5, "Body", MUTED)
        self.pdf.showPage()


def main():
    fonts()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    brief = Brief()
    brief.first()
    brief.second()
    brief.pdf.save()


if __name__ == "__main__":
    main()

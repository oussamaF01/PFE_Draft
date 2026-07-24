"""Generate the illustrative handover and ping-pong comparison figure."""

from pathlib import Path
import subprocess


METHODS = [
    "Standard A3",
    "Rule-based\ncontroller",
    "PPO + learned\nlower level",
    "Joint training +\nsafe admission",
]
TOTAL_HANDOVERS = [11, 6, 10, 9]
PING_PONG_HANDOVERS = [2, 1, 2, 1]


def main() -> None:
    width, height = 1400, 820
    left, top, plot_width, plot_height = 120, 105, 1190, 570
    maximum = 13
    scale = plot_height / maximum
    centers = [260, 550, 840, 1130]
    bar_width = 72
    elements = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">',
        '<rect width="100%" height="100%" fill="white"/>',
        '<style>text{font-family:Arial,sans-serif;fill:#171717}.title{font-size:34px;font-weight:700}'
        '.axis{font-size:21px}.label{font-size:19px}.value{font-size:18px;font-weight:600}'
        '.grid{stroke:#b8b8b8;stroke-width:1;stroke-dasharray:7 6}</style>',
        f'<text class="title" x="{width / 2}" y="50" text-anchor="middle">'
        "Handover activity and ping-pong behaviour</text>",
    ]

    for tick in range(0, 13, 2):
        y = top + plot_height - tick * scale
        elements.extend(
            [
                f'<line class="grid" x1="{left}" y1="{y:.1f}" x2="{left + plot_width}" y2="{y:.1f}"/>',
                f'<text class="axis" x="{left - 18}" y="{y + 7:.1f}" text-anchor="end">{tick}</text>',
            ]
        )

    elements.extend(
        [
            f'<line x1="{left}" y1="{top}" x2="{left}" y2="{top + plot_height}" stroke="#222" stroke-width="2"/>',
            f'<line x1="{left}" y1="{top + plot_height}" x2="{left + plot_width}" '
            f'y2="{top + plot_height}" stroke="#222" stroke-width="2"/>',
            f'<text class="axis" transform="translate(35 {top + plot_height / 2}) rotate(-90)" '
            'text-anchor="middle">Handover count</text>',
        ]
    )

    for center, method, total, ping_pong in zip(
        centers, METHODS, TOTAL_HANDOVERS, PING_PONG_HANDOVERS
    ):
        for x, value, color in (
            (center - bar_width - 5, total, "#2878b5"),
            (center + 5, ping_pong, "#f47a19"),
        ):
            bar_height = value * scale
            y = top + plot_height - bar_height
            elements.extend(
                [
                    f'<rect x="{x}" y="{y:.1f}" width="{bar_width}" height="{bar_height:.1f}" fill="{color}"/>',
                    f'<text class="value" x="{x + bar_width / 2}" y="{y - 10:.1f}" '
                    f'text-anchor="middle">{value}</text>',
                ]
            )
        lines = method.split("\n")
        elements.append(
            f'<text class="label" x="{center}" y="{top + plot_height + 38}" text-anchor="middle">'
        )
        for index, line in enumerate(lines):
            elements.append(
                f'<tspan x="{center}" dy="{0 if index == 0 else 23}">{line}</tspan>'
            )
        elements.append("</text>")

    legend_x, legend_y = 1020, 78
    elements.extend(
        [
            f'<rect x="{legend_x}" y="{legend_y}" width="290" height="82" rx="6" fill="white" stroke="#aaa"/>',
            f'<rect x="{legend_x + 16}" y="{legend_y + 15}" width="32" height="18" fill="#2878b5"/>',
            f'<text class="label" x="{legend_x + 60}" y="{legend_y + 31}">Total handovers</text>',
            f'<rect x="{legend_x + 16}" y="{legend_y + 49}" width="32" height="18" fill="#f47a19"/>',
            f'<text class="label" x="{legend_x + 60}" y="{legend_y + 65}">Ping-pong handovers</text>',
            "</svg>",
        ]
    )

    image_dir = Path(__file__).resolve().parents[1] / "img"
    svg_output = image_dir / "pingpong_comparison.svg"
    png_output = image_dir / "pingpong_comparison.png"
    svg_output.write_text("\n".join(elements), encoding="utf-8")
    subprocess.run(
        ["inkscape", str(svg_output), "--export-filename", str(png_output), "--export-width", "1800"],
        check=True,
    )


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Render the tfim-chain × peps empty size ladder as an accessible SVG."""

from pathlib import Path


output = Path(__file__).with_name("ladder.svg")
output.write_text(
    """<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="700" viewBox="0 0 1200 700" role="img" aria-labelledby="title desc">
  <title id="title">TFIM chain times PEPS size ladder</title>
  <desc id="desc">No ladder rungs were submitted because the PEPS method card is scoped to two-dimensional quantum and classical lattice problems, while the requested TFIM chain is one-dimensional.</desc>
  <rect width="1200" height="700" fill="#ffffff"/>
  <text x="90" y="78" font-family="Arial, Helvetica, sans-serif" font-size="36" font-weight="700" fill="#111111">tfim-chain × peps — size ladder</text>
  <text x="90" y="120" font-family="Arial, Helvetica, sans-serif" font-size="22" fill="#4d4d4d">Runtime status: UNSUITABLE · no physics runs submitted</text>
  <line x1="150" y1="545" x2="1110" y2="545" stroke="#222222" stroke-width="3"/>
  <line x1="150" y1="180" x2="150" y2="545" stroke="#222222" stroke-width="3"/>
  <text x="630" y="620" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="22" fill="#222222">Requested chain size L</text>
  <text x="52" y="365" text-anchor="middle" transform="rotate(-90 52 365)" font-family="Arial, Helvetica, sans-serif" font-size="22" fill="#222222">Requested core·h</text>
  <line x1="150" y1="545" x2="1110" y2="545" stroke="#999999" stroke-width="2" stroke-dasharray="9 10"/>
  <text x="130" y="553" text-anchor="end" font-family="Arial, Helvetica, sans-serif" font-size="19" fill="#333333">0.0</text>
  <rect x="320" y="240" width="620" height="200" rx="18" fill="#f2f2f2" stroke="#D55E00" stroke-width="4"/>
  <circle cx="390" cy="310" r="27" fill="#D55E00"/>
  <path d="M377 297 L403 323 M403 297 L377 323" stroke="#ffffff" stroke-width="7" stroke-linecap="round"/>
  <text x="445" y="305" font-family="Arial, Helvetica, sans-serif" font-size="28" font-weight="700" fill="#111111">Scope gate stopped the ladder</text>
  <text x="445" y="350" font-family="Arial, Helvetica, sans-serif" font-size="21" fill="#333333">PEPS/CTMRG card: 2D lattice problems</text>
  <text x="445" y="386" font-family="Arial, Helvetica, sans-serif" font-size="21" fill="#333333">Requested model: 1D TFIM chain</text>
  <text x="630" y="500" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="21" font-weight="700" fill="#D55E00">0 submitted rungs · 0.0 core·h</text>
  <text x="90" y="670" font-family="Arial, Helvetica, sans-serif" font-size="17" fill="#555555">Scope evidence: skills/method-peps/SKILL.md:32</text>
</svg>
""",
    encoding="utf-8",
)
print(f"wrote {output}", flush=True)

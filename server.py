#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Authoritative BaZi ShenSha MCP Server.

Provides tools to calculate classical BaZi ShenSha strictly according to
the reference PDF 《八字神煞大全详解》.

Can run via:
1. stdio mode (for OpenCode / Claude Desktop MCP integration)
2. Streamable HTTP / SSE mode (for remote microservice calling)
3. Direct JSON CLI mode (for backward compatibility with shen_sha_bridge.py)
"""
import argparse
import json
import os
import sys
from typing import Dict, List, Optional, Any

from mcp.server.fastmcp import FastMCP
from service.shensha_engine import compute_all_shensha

mcp = FastMCP("bazi-shensha-mcp")

@mcp.tool()
def calculate_bazi_shensha(
    year_gan: str,
    year_zhi: str,
    month_gan: str,
    month_zhi: str,
    day_gan: str,
    day_zhi: str,
    hour_gan: str,
    hour_zhi: str,
    gender: str = "男",
    include_details: bool = False
) -> Dict[str, Any]:
    """计算四柱八字神煞（严格基于《八字神煞大全详解》正统查法）。
    
    参数:
        year_gan: 年柱天干 (如 "丁")
        year_zhi: 年柱地支 (如 "丑")
        month_gan: 月柱天干 (如 "甲")
        month_zhi: 月柱地支 (如 "辰")
        day_gan: 日柱天干 (如 "辛")
        day_zhi: 日柱地支 (如 "巳")
        hour_gan: 时柱天干 (如 "甲")
        hour_zhi: 时柱地支 (如 "午")
        gender: 性别 ("男" 或 "女")
        include_details: 是否包含起例来源和规则依据
    """
    res = compute_all_shensha(
        year_gan, year_zhi,
        month_gan, month_zhi,
        day_gan, day_zhi,
        hour_gan, hour_zhi,
        gender=gender
    )
    if not include_details:
        return {
            "pillars": res["pillars"],
            "overall": [o["name"] for o in res["overall"]]
        }
    return res

@mcp.tool()
def calculate_flow_shensha(
    year_gan: str,
    year_zhi: str,
    month_gan: str,
    month_zhi: str,
    day_gan: str,
    day_zhi: str,
    target_gan_zhis: List[str],
    gender: str = "男"
) -> Dict[str, List[str]]:
    """为大运、流年柱批量计算神煞（将目标干支置于运限柱位置查煞）。
    
    参数:
        year_gan: 原命局年干
        year_zhi: 原命局年支
        month_gan: 原命局月干
        month_zhi: 原命局月支
        day_gan: 原命局日干
        day_zhi: 原命局日支
        target_gan_zhis: 待测运限干支列表 (如 ["丙戌", "丁亥", "戊子"])
        gender: 性别 ("男" 或 "女")
    """
    result: Dict[str, List[str]] = {}
    for gz in target_gan_zhis:
        if not gz or len(gz) < 2:
            continue
        tg, tz = gz[0], gz[1]
        calc = compute_all_shensha(
            year_gan, year_zhi,
            month_gan, month_zhi,
            day_gan, day_zhi,
            tg, tz,
            gender=gender
        )
        result[gz] = calc["pillars"]["hour"]
    return result

def run_cli_pipe():
    """Support stdin/stdout JSON pipe for existing bridge callers."""
    try:
        raw = sys.stdin.read()
        if not raw.strip():
            return
        data = json.loads(raw)
        gender = data.get("gender", "男")
        targets = data.get("targets")
        
        yg = data.get("yearGan", "")
        yz = data.get("yearZhi", "")
        mg = data.get("monthGan", "")
        mz = data.get("monthZhi", "")
        dg = data.get("dayGan", "")
        dz = data.get("dayZhi", "")

        if isinstance(targets, list):
            res = calculate_flow_shensha(yg, yz, mg, mz, dg, dz, targets, gender=gender)
            print(json.dumps(res, ensure_ascii=False))
            return

        hg = data.get("hourGan", "")
        hz = data.get("hourZhi", "")
        res = compute_all_shensha(yg, yz, mg, mz, dg, dz, hg, hz, gender=gender)
        print(json.dumps(res["pillars"], ensure_ascii=False))
    except Exception as e:
        print(json.dumps({"error": str(e)}), file=sys.stderr)
        sys.exit(1)

def main():
    parser = argparse.ArgumentParser(description="BaZi ShenSha MCP Server")
    parser.add_argument("--transport", choices=["stdio", "sse", "pipe"], default="stdio",
                        help="Transport protocol (stdio, sse, or pipe for legacy bridge)")
    parser.add_argument("--host", default="127.0.0.1", help="Host for SSE server")
    parser.add_argument("--port", type=int, default=18105, help="Port for SSE server")
    args = parser.parse_args()

    if args.transport == "pipe":
        run_cli_pipe()
    elif args.transport == "sse":
        mcp.run(transport="sse")
    else:
        mcp.run(transport="stdio")

if __name__ == "__main__":
    main()

"""OLLI 估值模型(仅用标准库)。金额单位:百万美元;每股单位:美元。
运行: python3 model.py   —— 修改下方假设即可重算报告中的全部估值数字。"""

PRICE, SHARES, CASH = 98.74, 58.64, 399.2   # 2026-12-24 收盘 / 流通股 / Q3 末现金+投资
TAX = 0.25

# ---------- FY26 指引中值与关税退款还原 ----------
FY25 = dict(rev=2649.2, oi=297.7, eps=3.86)
FY26 = dict(rev=2945.5, oi=349.5, eps=4.65, sh=59.8, da=62.0, sbc=14.5)  # sbc 为估算
REFUND = 28.3
NET_REFUND_EPS = 0.155            # 电话会上分析师提出、CFO 认可的 $0.15-0.16


def fy26_bridge():
    gross = REFUND * (1 - TAX) / FY26["sh"]
    print("== FY26 关税退款还原 ==")
    print(f"退款毛影响/股 {gross:.3f}; 剔除毛影响 EPS {FY26['eps']-gross:.2f} "
          f"({(FY26['eps']-gross)/FY25['eps']-1:+.1%}); 剔除净影响 EPS "
          f"{FY26['eps']-NET_REFUND_EPS:.2f} ({(FY26['eps']-NET_REFUND_EPS)/FY25['eps']-1:+.1%})")
    oi_x = FY26["oi"] - REFUND
    print(f"营业利润率: FY25 {FY25['oi']/FY25['rev']:.2%}, FY26 报告 {FY26['oi']/FY26['rev']:.2%}, "
          f"剔除退款 {oi_x/FY26['rev']:.2%}; 剔除后营业利润增速 {oi_x/FY25['oi']-1:+.1%}")
    # Q4 隐含
    s, o = FY26["rev"] - 2080.4, FY26["oi"] - 236.5
    e = FY26["eps"] - (0.91 + 1.42 + 0.80)
    print(f"Q4 隐含: 收入 {s:.1f} ({s/779.3-1:+.1%}), 营业利润 {o:.1f} ({o/109.1-1:+.1%}), "
          f"EPS {e:.2f} ({e/1.39-1:+.1%})")


def multiples():
    cap = PRICE * SHARES
    ev = cap - CASH
    ebitda = FY26["oi"] + FY26["da"] + FY26["sbc"]
    fcf = (296.5 + 143.2 - 114.2) - (101.9 + 100.3 - 83.9)
    print("\n== 当前估值 ==")
    print(f"市值 {cap:.0f}, 现金/股 {CASH/SHARES:.2f}, EV(不含租赁) {ev:.0f}")
    print(f"P/E: FY26 {PRICE/4.65:.1f}x, FY26 剔除净退款 {PRICE/4.495:.1f}x, 剔除毛退款 "
          f"{PRICE/4.295:.1f}x, FY27 一致预期 {PRICE/5.03:.1f}x")
    print(f"EV/调整后EBITDA FY26 {ev/ebitda:.1f}x, 剔除退款 {ev/(ebitda-REFUND):.1f}x")
    print(f"TTM FCF {fcf:.0f}, FCF 收益率 {fcf/cap:.1%}")


def quality():
    print("\n== 回报率与单店效率 ==")
    nopat = FY25["oi"] * (1 - TAX)
    ic1, ic0 = 1888.1 - 562.8, 1695.3 - 428.7
    ic = (ic1 + ic0) / 2
    print(f"FY25 ROIC(不含租赁) {nopat/ic:.1%}, 剔除商誉与商标 {nopat/(ic-444.9-230.6):.1%}")
    # 收入 / 期初期末平均门店
    for y, r, a, b in [("FY23(53周)", 2102.7, 468, 512), ("FY24", 2271.7, 512, 559),
                       ("FY25", 2649.2, 559, 645), ("FY26E", 2945.5, 645, 718)]:
        print(f"{y}: 平均单店收入 {r/((a+b)/2):.2f}")
    print(f"Q3 单店库存: {801.9/718:.3f} vs {702.8/645:.3f} ({801.9/718/(702.8/645)-1:+.1%})")


# ---------- 情景:12 个月目标价 = FY28E EPS x 远期市盈率 ----------
SCEN = {  # 概率, FY27 收入增速, 营业利润率, 利息收入, 稀释股数, FY28 EPS 增速, 市盈率
    "牛市": (0.25, 0.115, 0.118, 20, 57.8, 0.145, 23.0),
    "基准": (0.50, 0.103, 0.113, 19, 58.3, 0.115, 19.5),
    "熊市": (0.25, 0.075, 0.100, 17, 58.5, 0.050, 15.0),
}


def scenarios():
    print("\n== 情景估值 ==")
    ev = 0
    for k, (p, g, m, i, sh, g2, pe) in SCEN.items():
        rev = FY26["rev"] * (1 + g)
        e27 = (rev * m + i) * (1 - TAX) / sh
        e28 = e27 * (1 + g2)
        t = e28 * pe
        ev += p * t
        print(f"{k}: 收入 {rev:.0f}, FY27 EPS {e27:.2f}, FY28 EPS {e28:.2f}, x{pe} => "
              f"${t:.0f} ({t/PRICE-1:+.0%})")
    print(f"概率加权 ${ev:.0f} ({ev/PRICE-1:+.1%}); 要求 15% 预期回报的买入价 ${ev/1.15:.0f}, "
          f"25% 为 ${ev/1.25:.0f}")
    return ev


# ---------- 10 年 DCF ----------
G = [0.103, 0.105, 0.10, 0.095, 0.09, 0.08, 0.07, 0.06, 0.05, 0.04]


def dcf(wacc=0.085, tg=0.03, m_end=0.12, gadj=0.0):
    rev, pv = FY26["rev"], 0.0
    for t, g in enumerate(G, 1):
        g += gadj
        new = rev * (1 + g)
        m = 0.113 + (m_end - 0.113) * (t - 1) / 9
        reinvest = new * (0.017 - 0.008 * (t - 1) / 9)     # 资本开支减折旧
        nwc = 0.15 * (new - rev)
        fcf = new * m * (1 - TAX) - reinvest - nwc         # SBC 视为真实费用,不加回
        pv += fcf / (1 + wacc) ** t
        rev = new
    # 终值年:增长放缓至 tg,营运资本与净资本开支同步下降
    nrev = rev * (1 + tg)
    tf = nrev * m_end * (1 - TAX) - nrev * 0.006 - 0.15 * (nrev - rev)
    tv = tf / (wacc - tg) / (1 + wacc) ** len(G)
    return (pv + tv + CASH) / SHARES, tv / (pv + tv), rev


def solve(f, lo, hi):
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(mid) < PRICE else (lo, mid)
    return mid


def show_dcf():
    v, tvs, r = dcf()
    print(f"\n== DCF ==\n基准 ${v:.0f}/股, 终值占比 {tvs:.0%}, 第10年收入 {r:.0f} "
          f"(CAGR {(r/FY26['rev'])**0.1-1:.1%})")
    print("WACC \\ 终值营业利润率   11%   12%   13%")
    for w in (0.08, 0.085, 0.09, 0.095):
        print(f"{w:.1%}                 " + "  ".join(f"${dcf(w, m_end=m)[0]:.0f}" for m in (.11, .12, .13)))
    ga = solve(lambda x: dcf(gadj=x)[0], -0.08, 0.08)
    r = dcf(gadj=ga)[2]
    print(f"反向 DCF: 现价隐含 10 年收入 CAGR {(r/FY26['rev'])**0.1-1:.1%} (终值利润率12%, WACC 8.5%); "
          f"或增长不变时终值利润率 {solve(lambda x: dcf(m_end=x)[0], .03, .2):.1%}")


if __name__ == "__main__":
    fy26_bridge(); multiples(); quality(); scenarios(); show_dcf()

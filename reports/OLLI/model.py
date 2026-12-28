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


# ---------- 单店经济性(FY25 年报附注 12;平均单店收入为公司披露) ----------
PL = {  # FY25,百万美元
    "商品与供应链成本": 1576.3, "门店及总部人工等": 480.3, "租金等占用成本": 142.1,
    "广告": 73.5, "股权激励": 13.1, "折旧摊销": 41.0, "开业费": 25.3}
AVG_STORE_SALES, SQFT = 4.325, 32000


def unit_economics():
    rev = FY25["rev"]
    n = rev / AVG_STORE_SALES
    print(f"\n== 单店模型 (FY25 加权平均门店 {n:.1f}) ==")
    for k, v in PL.items():
        print(f"  {k}: 每$100销售 {v/rev*100:.1f}; 每店 ${v/n*1000:.0f}k")
    print(f"  营业利润: 每$100销售 {FY25['oi']/rev*100:.1f}; 每店 ${FY25['oi']/n*1000:.0f}k")
    print(f"  坪效 ${AVG_STORE_SALES*1e6/SQFT:.0f}/平方英尺, 占用成本 ${142.1/n*1e6/SQFT:.2f}/平方英尺, "
          f"库存周转 {1576.3/((650.3+552.5)/2):.2f}x")
    # 新店生产率 NSP = (收入增速 - 同店增速) / 平均门店增速
    n24, n26 = 2271.7 / 4.271, ((645+672)/2 + (672+686)/2 + (686+718)/2 + 718) / 4
    g25, g26 = n / n24 - 1, n26 / n - 1
    print(f"  NSP: FY25 {(0.166-0.037)/g25:.0%} (门店 {g25:+.1%}), FY26E "
          f"{(FY26['rev']/rev-1-0.0045)/g26:.0%} (门店 {g26:+.1%})")
    q = (686 + 718) / (613 + 645) - 1
    print(f"  Q3: 门店 {q:+.1%}, NSP {(0.108-0.011)/q:.0%}")
    n27 = 718 + 45
    print(f"  FY27 收入推演: 门店 {n27/n26-1:+.1%} x NSP 85% + 同店 1.2% = {(n27/n26-1)*.85+.012:.1%}")


def sensitivities():
    r, sh = FY26["rev"] * 1.103, 58.3
    k = (1 - TAX) / sh
    print("\n== FY27 EPS 敏感性 ==")
    print(f"同店 1 个百分点 (28% 利润转化) ${r*.01*.28*k:.2f}; 毛利率 10bp ${r*.001*k:.3f}; "
          f"股数 1% ${4.97*.01:.2f}; 市盈率 1 倍 = ${5.03:.2f}/股")


# ---------- 主营业务拆分估值:存量门店 + 未来新店 + 现金 ----------
def store_sotp(total=1300, sales=3.8, inc_margin=0.13, invest=1.3, wacc=0.085, g=0.02,
               base_oi=None, per_year=75, verbose=False):
    """存量:剔除净退款、加回开业费后的利润按 2% 永续增长折现(再投资率 10%)。
    新店:每店税后利润同法折现减去投资;按每年 75 家开出,折现到今天。"""
    oi = base_oi if base_oi is not None else FY26["oi"] - NET_REFUND_EPS*FY26["sh"]/(1-TAX)
    exist = (oi + 21) * (1 - TAX) * 0.9 / (wacc - g)
    npv = sales * inc_margin * (1 - TAX) * 0.9 / (wacc - g) - invest
    left, t, pipe = total - 718, 0.5, 0.0
    while left > 0:
        k = min(per_year, left)
        pipe += k * npv * ((1 + g) / (1 + wacc)) ** t
        left -= k; t += 1
    a, b, c = exist / SHARES, pipe / SHARES, CASH / SHARES
    if verbose:
        print(f"存量 718 店 ${a:.0f} + 未来 {total-718} 店 ${b:.0f} (每店 NPV ${npv:.1f}m) + 现金 ${c:.0f} "
              f"= ${a+b+c:.0f}; 每家存量店价值 ${exist/718:.1f}m")
        print(f"现价隐含的未来新店价值 ${PRICE-a-c:.0f}/股, 占股价 {(PRICE-a-c)/PRICE:.0%}")
    return a + b + c


def show_sotp():
    print("\n== 主营业务拆分估值 ==")
    v = store_sotp(verbose=True)
    print(f"一年后滚动价值 ${v*1.085:.0f}")
    print("终局门店 \\ 新店增量利润率  10%  13%  15%")
    for t in (718, 900, 1050, 1300, 1500):
        print(f"{t:5d}  " + "  ".join(f"${store_sotp(t, inc_margin=m):.0f}" for m in (.10, .13, .15)))
    print(f"存量利润率 -1pp: ${store_sotp(base_oi=337.1-29.5):.0f}; +1pp: ${store_sotp(base_oi=337.1+29.5):.0f}")
    print(f"WACC 8%: ${store_sotp(wacc=.08):.0f}; 9%: ${store_sotp(wacc=.09):.0f}")


def category_pe():
    """按收入占比,用最接近业态的上市公司远期市盈率加权(StockAnalysis, 2026-12-24)。"""
    c = [("消耗品", .319, (17.04+19.37)/2), ("家居", .283, 25.41),
         ("季节品", .191, 15.73), ("其他", .207, (22.17+18.09)/2)]
    pe = sum(w * p for _, w, p in c)
    print("\n== 品类对标市盈率 ==")
    for n, w, p in c:
        print(f"  {n}: {w:.1%} x {p:.1f}")
    print(f"  加权 {pe:.1f}x x FY27 一致预期 5.03 = ${pe*5.03:.0f}; 按本文 4.97 = ${pe*4.97:.0f}")
    for n, t in (("最低", 97), ("平均", 110.81), ("最高", 130)):
        print(f"  分析师目标价{n} ${t} 隐含 FY27 市盈率 {t/5.03:.1f}x")


if __name__ == "__main__":
    fy26_bridge(); multiples(); quality(); scenarios(); show_dcf()
    unit_economics(); sensitivities(); show_sotp(); category_pe()

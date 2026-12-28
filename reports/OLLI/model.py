"""OLLI 估值模型 第三版(仅用标准库)。百万美元 / 每股美元。运行: python3 model.py
估值基准日:FY26 年末(2027-01-30),首个预测年度为 FY27;距报告日约一个月,不再折现。"""

PRICE, SHARES_NOW = 98.74, 58.64          # 2026-12-24 收盘;2026-12-01 流通股(10-Q 封面)
TAX, WACC, G_LT = 0.25, 0.085, 0.02       # 拆分法与 DCF 使用同一组 WACC / 永续增长
CASH_Q3, CASH_YE = 399.2, 505.0           # Q3 末实际;年末为管理层"超过 5 亿"的指引
SH_YE = 58.6                              # FY26 年末稀释股数估算
FY25 = dict(rev=2649.2, oi=297.7, preopen=25.3)
FY26 = dict(rev=2945.5, oi=349.5, preopen=21.0, eps=4.65, sh=59.8, da=62.0, sbc=14.5, capex=112.5)
REFUND, NET_REFUND_EPS = 28.3, 0.155      # 毛退款;电话会认可的净影响 $0.15-0.16
CONS27, NTM_EPS = 5.03, 98.74 / 20.60     # FY27 一致预期;StockAnalysis 远期市盈率隐含的 EPS
PERP = lambda g: (1 + g) / (WACC - g)     # 以 FY26 现金流为基数的永续倍数

OI_NET = FY26["oi"] - NET_REFUND_EPS * FY26["sh"] / (1 - TAX)   # 剔除退款净影响
CORE_OI = OI_NET + FY26["preopen"]                              # 再加回开业费
CORE_M = CORE_OI / FY26["rev"]


def quality():
    print("== 盈利还原 ==")
    print(f"营业利润 指引 {FY26['oi']}, 剔除净退款 {OI_NET:.1f} ({OI_NET/FY26['rev']:.2%}), "
          f"剔除毛退款 {FY26['oi']-REFUND:.1f}; 加回开业费的核心利润率 {CORE_M:.2%} "
          f"(FY25 {(FY25['oi']+FY25['preopen'])/FY25['rev']:.2%})")
    core = {"FY19": (1408.2, 171.9+13.1), "FY23": (2102.7, 227.8+14.1),
            "FY24": (2271.7, 249.5+19.3+5.5), "FY25": (2649.2, 297.7+25.3), "FY26E": (FY26["rev"], CORE_OI)}
    for a, b in (("FY19", "FY25"), ("FY23", "FY25"), ("FY24", "FY25"), ("FY25", "FY26E")):
        (r0, o0), (r1, o1) = core[a], core[b]
        print(f"  历史增量核心利润率 {a}->{b}: {(o1-o0)/(r1-r0):.1%}")
    comp = 1.0
    for c in (.156, -.111, -.030, .057, .028, .037): comp *= 1 + c
    cpi = 321.96 / 255.65
    print(f"六年累计: 同店 {comp-1:+.1%}, CPI {cpi-1:+.1%}, 实际同店 {comp/cpi-1:+.1%}")


# ---------- 新店 ----------
NEW_SALES = 3.8
def invest_per_store(verbose=False):
    inv = (650.3 - 169.3) / 645                         # FY25 末净存货 / 店
    pre = FY26["preopen"] / 75
    cap = (FY26["capex"] - FY26["da"]) / 75              # 超过折旧的资本开支全部算给新店(含配送中心)
    if verbose:
        t = inv + pre + cap
        e = NEW_SALES * (CORE_M + FY26["da"] / FY26["rev"])
        print(f"\n== 新店投入(自下而上) ==\n净存货 {inv:.2f} + 开业费 {pre:.2f} + 增长性资本开支 {cap:.2f} = ${t:.2f}m; "
              f"分摊总部后税前现金利润 ${e:.2f}m/年; 静态回收 {t/e:.1f} 年 (按公司 $1.0m 口径 {1/e:.1f} 年)")
    return inv + pre + cap


def sotp(total=1300, m=None, invest=None, g=G_LT, cannibal=0.0, core=None, per_year=75, parts=False):
    m = CORE_M if m is None else m
    invest = invest_per_store() if invest is None else invest
    keep = 1 - g / 0.20                                  # 再投资率 = 增长率 / 20% 增量回报
    core = CORE_OI if core is None else core
    exist = core * (1 - TAX) * keep * PERP(g)
    per = (NEW_SALES * m - cannibal * NEW_SALES * 0.28) * (1 - TAX) * keep / (WACC - g) - invest
    left, t, pipe = total - 718, 0.5, 0.0
    while left > 0:
        k = min(per_year, left)
        pipe += k * per * ((1 + g) / (1 + WACC)) ** t
        left -= k; t += 1
    r = exist / SH_YE, pipe / SH_YE, CASH_YE / SH_YE
    return (*r, per, exist, pipe) if parts else sum(r)


def show_sotp():
    a, b, c, per, E, P = sotp(parts=True)
    print("\n== 门店拆分 ==")
    print(f"存量 {E:.0f} (${a:.1f}) + 新店 {P:.0f} (${b:.1f}, 每店净值 ${per:.2f}m) + 现金 {CASH_YE:.0f} (${c:.1f}) "
          f"= {E+P+CASH_YE:.0f} (${a+b+c:.1f}); 占比 {a/(a+b+c):.0%}/{b/(a+b+c):.0%}/{c/(a+b+c):.0%}")
    print(f"现价隐含新店价值 ${PRICE-a-c:.1f}/股 = 模型值的 {(PRICE-a-c)/b:.0%}")
    print("不开新店(存量+现金),按存量永续增长率:", {f"{g:.0%}": round(sum(sotp(718, g=g, parts=True)[:3])) for g in (0, .01, .02)})
    print("终局门店 x 新店利润率 10% / 12.2% / 13% / 15%")
    for t in (850, 1050, 1300, 1500):
        print(f"  {t}: " + " ".join(f"${sotp(t, m):.0f}" for m in (.10, CORE_M, .13, .15)))
    print("终局门店 x 新店额外分流 0% / 10% / 20%")
    for t in (1050, 1300, 1500):
        print(f"  {t}: " + " ".join(f"${sotp(t, cannibal=x):.0f}" for x in (0, .1, .2)))
    d = FY26["rev"] * .01
    print(f"存量利润率 ±1pp: ${sotp(core=CORE_OI-d):.0f} / ${sotp(core=CORE_OI+d):.0f}; "
          f"投入 $1.0m/$2.0m: ${sotp(invest=1.0):.0f} / ${sotp(invest=2.0):.0f}; 退款毛口径: "
          f"${sotp(core=FY26['oi']-REFUND+21, m=(FY26['oi']-REFUND+21)/FY26['rev']):.0f}")


# ---------- DCF:与拆分法共用 WACC、永续增长、基准日 ----------
G = [0.103, 0.10, 0.10, 0.095, 0.09, 0.08, 0.07, 0.06, 0.05, 0.04]
def dcf(wacc=WACC, tg=G_LT, m_end=0.12, gadj=0.0):
    rev, pv = FY26["rev"], 0.0
    for t, g in enumerate(G, 1):
        g += gadj; new = rev * (1 + g)
        m = 0.113 + (m_end - 0.113) * (t - 1) / 9
        fcf = new * m * (1 - TAX) - new * (0.017 - 0.008 * (t - 1) / 9) - 0.15 * (new - rev)
        pv += fcf / (1 + wacc) ** t; rev = new
    n = rev * (1 + tg)
    tv = (n * m_end * (1 - TAX) - n * 0.006 - 0.15 * (n - rev)) / (wacc - tg) / (1 + wacc) ** 10
    return (pv + tv + CASH_YE) / SH_YE, tv / (pv + tv), rev


def solve(f, lo, hi):
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(mid) < PRICE else (lo, mid)
    return mid


def show_dcf():
    v, s, r = dcf()
    print(f"\n== DCF ==\n${v:.0f}, 终值占比 {s:.0%}, 第10年收入 {r:.0f} (CAGR {(r/FY26['rev'])**.1-1:.1%}); 永续增长 3% 时 ${dcf(tg=.03)[0]:.0f}")
    for w in (.08, .085, .09, .095):
        print(f"  WACC {w:.1%}: " + " ".join(f"${dcf(w, m_end=m)[0]:.0f}" for m in (.11, .12, .13)))
    ga = solve(lambda x: dcf(gadj=x)[0], -.08, .08); r = dcf(gadj=ga)[2]
    print(f"  现价隐含收入 CAGR {(r/FY26['rev'])**.1-1:.1%}; 或终值利润率 {solve(lambda x: dcf(m_end=x)[0], .03, .2):.1%}")


# ---------- 情景:利润、现金、回购、股数逐年联动 ----------
SCEN = {  # 概率, (FY27,FY28)收入增速, (FY27,FY28)营业利润率, 回购均价, 市盈率
    "牛市": (0.25, (0.115, 0.115), (0.118, 0.121), 115, 23.0),
    "基准": (0.50, (0.103, 0.100), (0.113, 0.114), 100, 19.5),
    "熊市": (0.25, (0.075, 0.065), (0.100, 0.099), 80, 15.0)}
def build(gs, ms, px, payout=0.5, y=0.04, issue=0.2):
    rev, cash, sh, out = FY26["rev"], CASH_YE, SH_YE, []
    for g, m in zip(gs, ms):
        new = rev * (1 + g)
        ni = (new * m + cash * y) * (1 - TAX)
        fcf = ni + new * .021 + new * .005 - new * .038 - .15 * (new - rev)
        bb = payout * fcf
        end = sh - bb / px + issue
        avg = (sh + end) / 2
        cash += fcf - bb
        out.append(dict(rev=new, ni=ni, fcf=fcf, bb=bb, cash=cash, sh=avg, eps=ni/avg)); rev, sh = new, end
    return out


def scenarios(pr=True, **k):
    tot = 0
    if pr: print("\n== 情景(回购 = 当年 FCF 的 50%) ==")
    for n, (p, gs, ms, px, pe) in SCEN.items():
        a, b = build(gs, ms, px, **k); t = b["eps"] * pe; tot += p * t
        if pr:
            for l, x in (("FY27", a), ("FY28", b)):
                print(f"{n} {l}: 收入 {x['rev']:.0f} 净利 {x['ni']:.0f} FCF {x['fcf']:.0f} 回购 {x['bb']:.0f} "
                      f"年末现金 {x['cash']:.0f} 股数 {x['sh']:.1f} EPS {x['eps']:.2f}")
            print(f"   目标价 ${t:.0f} ({t/PRICE-1:+.0%})")
    if pr:
        print(f"加权 ${tot:.0f} ({tot/PRICE-1:+.1%}); 对应 25% 回报的买入价 ${tot/1.25:.0f}, 20% ${tot/1.2:.0f}, 15% ${tot/1.15:.0f}")
    return tot


def buyback_test():
    print("\n== 回购压力测试(基准情景 FY28 EPS) ==")
    p, gs, ms, px, pe = SCEN["基准"]
    for n, po in (("零回购", 0), ("50% FCF", .5), ("100% FCF", 1)):
        x = build(gs, ms, px, payout=po)[1]
        print(f"  {n}: EPS {x['eps']:.2f}, 年末现金 {x['cash']:.0f}, 目标价 ${x['eps']*pe:.0f}; 三情景加权 ${scenarios(False, payout=po):.0f}")


def lease_check():
    cap = PRICE * SHARES_NOW; ev = cap - CASH_Q3; lease = 739.8
    ebitda = FY26["oi"] + FY26["da"] + FY26["sbc"] - NET_REFUND_EPS * FY26["sh"] / (1 - TAX)
    rent = 111.7 / 3 * 4
    print("\n== 租赁对账 ==")
    print(f"不含租赁: EV {ev:.0f} / EBITDA {ebitda:.0f} = {ev/ebitda:.1f}x; 含租赁: EV {ev+lease:.0f} / EBITDAR "
          f"{ebitda+rent:.0f} = {(ev+lease)/(ebitda+rent):.1f}x (年化经营租赁成本 {rent:.0f})")


def cross_check():
    c = [("消耗品", .319, (17.04+19.37)/2), ("家居", .283, 25.41), ("季节品", .191, 15.73), ("其他", .207, (22.17+18.09)/2)]
    pe = sum(w * p for _, w, p in c)
    x, y = [4, 8, 4.6, 1, 3.1, 15.9], [25.41, 22.17, 19.37, 18.09, 17.04, 15.73]
    mx, my = sum(x)/6, sum(y)/6
    cor = sum((a-mx)*(b-my) for a, b in zip(x, y)) / (sum((a-mx)**2 for a in x) * sum((b-my)**2 for b in y)) ** .5
    print(f"\n== 品类对标 ==\n加权 {pe:.1f}x; 同口径远期 EPS {NTM_EPS:.2f} => ${pe*NTM_EPS:.0f} (第二版错配 FY27 EPS: ${pe*CONS27:.0f}); "
          f"六家同业 同店与市盈率相关系数 {cor:.2f}")
    a, _ = build(*SCEN["基准"][1:4]); k = (1 - TAX) / a["sh"]
    print(f"FY27 敏感性: 毛利率50bp ${a['rev']*.005*k:.2f}; 同店1pp(28%转化) ${a['rev']*.01*.28*k:.2f}; 股数1% ${a['eps']*.01:.2f}")


if __name__ == "__main__":
    quality(); invest_per_store(True); show_sotp(); show_dcf(); scenarios(); buyback_test(); lease_check(); cross_check()

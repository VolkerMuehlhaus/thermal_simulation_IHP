"""lo_core_lvs.cdl -> lo_tran.cir: the LO core oscillating (transient), one 0 V source per device terminal, the
power of each device averaged over the last TAVG. Coils: the designer's fitted models (lo_core/lo_cdl2spice.py of
the radar repo); MIM capacitors and varactor from the PDK; start-up kick as in the designer's netlist. Outputs
RXLO/TXLO open (they are AC coupled), PLL outputs into 10 pF + 50 ohm as in phased_chip/lo_core_post_tb.spice.
The .lib lines name the PDK's model files without a folder: ngspice finds them and the compiled models through the PDK's
.spiceinit (IHP-Open-PDK, libs.tech/ngspice) with PDK_ROOT and PDK set."""
import sys
VCC, VTUNE, BSEL = 2.5, 1.25, 0.0
TSTOP, TAVG, TSTEP = 20e-9, 4e-9, 0.5e-12
IND3 = {("10u", "150.0u"): ("169p", "1.11", "3.1f"), ("4u", "65.36u"): ("257.5p", "3.63", "8.2f"),
        ("4u", "83.47u"): ("345p", "5.13", "11.6f")}
lines = [l.split() for l in open(sys.argv[1]).read().splitlines() if l.strip() and not l.startswith("*")]
net = lambda n: {"GND": "0"}.get(n, n.lower())
out = ["* LO core of the 24 GHz radar chip (nySe08/radar-chip-24ghz, lo_core/layout/lo_core_lvs.cdl), transient; made by make_tran.py",
       ".lib cornerHBT.lib hbt_typ", ".lib cornerRES.lib res_typ",
       ".lib cornerMOSlv.lib mos_tt", ".lib cornerMOShv.lib mos_tt",
       ".lib cornerCAP.lib cap_typ", ".temp 27", ".options reltol=1e-4",
       f"Vcc vcc 0 {VCC}", f"Vtune vtune 0 {VTUNE}", f"Vbsel bsel 0 {BSEL}",
       "Ikick vcop 0 pulse(0 1m 0 5p 5p 10p 1)",
       "Cx1 pllp pllp_x 10p", "Rx1 pllp_x 0 50", "Cx2 plln plln_x 10p", "Rx2 plln_x 0 50"]
power, names = [], []
for t in lines:
    n = t[0]
    if n.startswith("."):
        continue
    p = dict(x.split("=") for x in t if "=" in x)
    kind = next((m for m in ("inductor3", "rfcmim", "sg13_hv_svaricap", "rppd", "rhigh", "rsil", "npn13G2", "sg13_lv_nmos") if m in t), None)
    if kind == "rfcmim":
        out.append(f"X{n} {net(t[1])} {net(t[2])} {net(t[3])} cap_rfcmim w={p['w']} l={p['l']}")
    elif kind == "sg13_hv_svaricap":
        out.append(f"X{n} {net(t[1])} {net(t[2])} {net(t[3])} 0 sg13_hv_svaricap l={p['l']} w={p['w']} Nx={p['Nx']}")
    elif kind == "inductor3":
        la, lc, lb = net(t[1]), net(t[2]), net(t[3]); Ls, Rs, Cp = IND3[(p["w"], p["d"])]
        out += [f"L{n}a {lc} {n}_ma {Ls}", f"R{n}a {n}_ma {la} {Rs}", f"L{n}b {lc} {n}_mb {Ls}", f"R{n}b {n}_mb {lb} {Rs}", f"C{n}p {la} {lb} {Cp}"]
    elif kind in ("rppd", "rhigh", "rsil"):
        a, b = net(t[1]), net(t[2])
        out += [f"Vi_{n} {a} {n}_a 0", f"X{n} {n}_a {b} 0 {kind} w={p['w']} l={p['l']}"]
        power.append(f"let p_{n} = mean(i(vi_{n})*(v({a})-v({b})))".replace("v(0)", "0")); names.append((n, kind, f"w={p['w']} l={p['l']}"))
    elif kind == "npn13G2":
        c, b, e = net(t[1]), net(t[2]), net(t[3])
        out += [f"Vc_{n} {c} {n}_c 0", f"Vb_{n} {b} {n}_b 0", f"X{n} {n}_c {n}_b {e} 0 npn13G2 Nx={p['Nx']}"]
        power.append(f"let p_{n} = mean(i(vc_{n})*(v({c})-v({e})) + i(vb_{n})*(v({b})-v({e})))".replace("v(0)", "0")); names.append((n, kind, f"Nx={p['Nx']}"))
    elif kind == "sg13_lv_nmos":
        d, g, s = net(t[1]), net(t[2]), net(t[3])
        out += [f"Vd_{n} {d} {n}_d 0", f"X{n} {n}_d {g} {s} 0 sg13_lv_nmos w={p['w']} l={p['l']} ng={p['ng']}"]
        power.append(f"let p_{n} = mean(i(vd_{n})*(v({d})-v({s})))".replace("v(0)", "0")); names.append((n, kind, f"w={p['w']} ng={p['ng']}"))
    else:
        raise ValueError(" ".join(t))
out += [".control", "set noaskquit",
        f"tran {TSTEP} {TSTOP} {TSTOP - TAVG} {TSTEP}",
        "let icc = mean(-i(vcc))", "print icc", f"let ptotal = {VCC}*icc", "print ptotal",
        "let vd = v(vcop)-v(vcon)", "let vdpp = maximum(vd)-minimum(vd)", "print vdpp",
        "meas tran tper trig vd val=0 rise=10 targ vd val=0 rise=30", "let fosc = 20/tper", "print fosc",
        "let pllpp = maximum(v(pllp_x)-v(plln_x))-minimum(v(pllp_x)-v(plln_x))", "print pllpp",
        "meas tran tdiv trig v(pllp_x) val=0 rise=3 targ v(pllp_x) val=0 rise=8", "let fdiv = 5/tdiv", "print fdiv"]
out += power
out += [f"echo POWER {n} {kind} {par} $&p_{n}" for n, kind, par in names]
out += ["let vpll = v(pllp_x)-v(plln_x)", "let itot = -i(vcc)", "set wr_singlescale", "set wr_vecnames",
        "wrdata lo_tran_waves.txt vd vpll itot"]
out += ["let psum = " + " + ".join(f"p_{n}" for n, _, _ in names), "print psum", ".endc", ".end"]
open(sys.argv[2], "w").write("\n".join(out) + "\n")

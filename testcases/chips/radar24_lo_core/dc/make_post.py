"""vco_locore_post.sp -> lo_post.cir, vco_locore_hyb.sp -> lo_hyb.cir: the LO core oscillating (transient) with
the designer's post-layout netlists (phased_chip/blocks/ of the radar repo). post: the LVS netlist with the fitted
coil models, one pi section per significant route and the designer's start-up kick. hyb, the designer's final
model: the routes' L and R of post with the capacitances of a KLayout-PEX extraction. As make_tran.py: one 0 V source per device
lead, the power of each device averaged over the last TAVG; the same supplies and loads (RX/TX LO outputs open,
PLL outputs into 10 pF + 50 ohm). The devices have the LVS names with an X in front.
The .lib lines name the PDK's model files without a folder: ngspice finds them and the compiled models through the PDK's
.spiceinit (IHP-Open-PDK, libs.tech/ngspice) with PDK_ROOT and PDK set."""
import sys
VCC, VTUNE, BSEL = 2.5, 1.25, 0.0
TSTOP, TAVG, TSTEP = 20e-9, 4e-9, 0.5e-12
WAVES = sys.argv[2].rsplit("/", 1)[-1].rsplit("\\", 1)[-1].rsplit(".", 1)[0] + "_waves.txt"
net = lambda n: {"gnd": "0"}.get(n.lower(), n.lower())
SOURCE = sys.argv[1].replace("\\", "/").rsplit("/", 1)[-1]
out = [f"* LO core of the 24 GHz radar chip (nySe08/radar-chip-24ghz, phased_chip/blocks/{SOURCE}), transient; made by make_post.py",
       ".lib cornerHBT.lib hbt_typ", ".lib cornerRES.lib res_typ",
       ".lib cornerMOSlv.lib mos_tt", ".lib cornerMOShv.lib mos_tt",
       ".lib cornerCAP.lib cap_typ", ".temp 27", ".options reltol=1e-4",
       f"Vcc vcc 0 {VCC}", f"Vtune vtune 0 {VTUNE}", f"Vbsel bsel 0 {BSEL}",
       "Cx1 pllp pllp_x 10p", "Rx1 pllp_x 0 50", "Cx2 plln plln_x 10p", "Rx2 plln_x 0 50"]
power, names, inside = [], [], None
for line in open(sys.argv[1]).read().splitlines():
    t = line.split()
    if not t or line.startswith("*"):
        continue
    if t[0].lower() == ".subckt":
        inside = t[1]
        if inside != "lo_core":
            out.append(line)
        continue
    if t[0].lower() == ".ends":
        if inside != "lo_core":
            out.append(line)
        inside = None
        continue
    if inside != "lo_core":
        out.append(line)
        continue
    p = dict(x.split("=") for x in t if "=" in x)
    plain = [x for x in t if "=" not in x]
    kind, n = plain[-1], t[0][1:]
    if t[0][0].upper() != "X":                     # L, R, C of the coils and routes, the kick
        out.append(" ".join([t[0]] + [net(x) for x in t[1:3]] + t[3:]))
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
    else:                                          # MIM capacitors, the varactor wrapper
        out.append(" ".join([t[0]] + [net(x) for x in plain[1:-1]] + [kind] + [x for x in t if "=" in x]))
out += [".control", "set noaskquit",
        f"tran {TSTEP} {TSTOP} {TSTOP - TAVG} {TSTEP}",
        "let icc = mean(-i(vcc))", "print icc", f"let ptotal = {VCC}*icc", "print ptotal",
        "let vd = v(vcop)-v(vcon)", "let vdpp = maximum(vd)-minimum(vd)", "print vdpp",
        "meas tran tper trig vd val=0 rise=10 targ vd val=0 rise=30", "let fosc = 20/tper", "print fosc",
        "let vpll = v(pllp_x)-v(plln_x)", "let pllpp = maximum(vpll)-minimum(vpll)", "print pllpp",
        "meas tran tdiv trig v(pllp_x) val=0 rise=3 targ v(pllp_x) val=0 rise=8", "let fdiv = 5/tdiv", "print fdiv",
        "let vtail = mean(v(vco_tail))", "print vtail"]
out += power
out += [f"echo POWER {n} {kind} {par} $&p_{n}" for n, kind, par in names]
out += ["let psum = " + " + ".join(f"p_{n}" for n, _, _ in names), "print psum",
        "let itot = -i(vcc)", "set wr_singlescale", "set wr_vecnames", f"wrdata {WAVES} vd vpll itot",
        ".endc", ".end"]
open(sys.argv[2], "w").write("\n".join(out) + "\n")

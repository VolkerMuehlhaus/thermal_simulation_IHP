"""lo_core_lvs.cdl -> lo_dc.cir: the LO core at its DC operating point, one 0 V source per device terminal so that
ngspice prints each device's power. Coils are shorts (two halves to the centre tap), MIM capacitors and the varactor
are left out (open at DC). VCC, VTUNE, BSEL as in the designer's testbench phased_chip/lo_core_post_tb.spice.
The .lib lines name the PDK's model files without a folder: ngspice finds them and the compiled models through the PDK's
.spiceinit (IHP-Open-PDK, libs.tech/ngspice) with PDK_ROOT and PDK set."""
import sys
VCC, VTUNE, BSEL = 2.5, 1.25, 0.0
lines = [l.split() for l in open(sys.argv[1]).read().splitlines() if l.strip() and not l.startswith("*")]
ports = next(t for t in lines if t[0] == ".SUBCKT")[2:]
net = lambda n: {"GND": "0"}.get(n, n.lower())
out = ["* LO core of the 24 GHz radar chip (nySe08/radar-chip-24ghz, lo_core/layout/lo_core_lvs.cdl) at DC; made by make_dc.py",
       ".lib cornerHBT.lib hbt_typ", ".lib cornerRES.lib res_typ",
       ".lib cornerMOSlv.lib mos_tt", ".temp 27",
       f"Vcc vcc 0 {VCC}", f"Vtune vtune 0 {VTUNE}", f"Vbsel bsel 0 {BSEL}"]
power, names = [], []
for t in lines:
    n = t[0]
    if n.startswith("."):
        continue
    p = dict(x.split("=") for x in t if "=" in x)
    kind = next((m for m in ("inductor3", "rfcmim", "sg13_hv_svaricap", "rppd", "rhigh", "rsil", "npn13G2", "sg13_lv_nmos") if m in t), None)
    if kind in ("rfcmim", "sg13_hv_svaricap"):
        continue
    if kind == "inductor3":
        out += [f"V{n}a {net(t[2])} {net(t[1])} 0", f"V{n}b {net(t[2])} {net(t[3])} 0"]
    elif kind in ("rppd", "rhigh", "rsil"):
        a, b = net(t[1]), net(t[2])
        out += [f"Vi_{n} {a} {n}_a 0", f"X{n} {n}_a {b} 0 {kind} w={p['w']} l={p['l']}"]
        power.append(f"let p_{n} = i(vi_{n})*(v({a})-v({b}))".replace("v(0)", "0")); names.append((n, kind, f"w={p['w']} l={p['l']}"))
    elif kind == "npn13G2":
        c, b, e = net(t[1]), net(t[2]), net(t[3])
        out += [f"Vc_{n} {c} {n}_c 0", f"Vb_{n} {b} {n}_b 0", f"X{n} {n}_c {n}_b {e} 0 npn13G2 Nx={p['Nx']}"]
        power.append(f"let p_{n} = i(vc_{n})*(v({c})-v({e})) + i(vb_{n})*(v({b})-v({e}))".replace("v(0)", "0")); names.append((n, kind, f"Nx={p['Nx']}"))
    elif kind == "sg13_lv_nmos":
        d, g, s = net(t[1]), net(t[2]), net(t[3])
        out += [f"Vd_{n} {d} {n}_d 0", f"X{n} {n}_d {g} {s} 0 sg13_lv_nmos w={p['w']} l={p['l']} ng={p['ng']}"]
        power.append(f"let p_{n} = i(vd_{n})*(v({d})-v({s}))".replace("v(0)", "0")); names.append((n, kind, f"w={p['w']} ng={p['ng']}"))
    else:
        raise ValueError(" ".join(t))
out += [".control", "op", "let icc = -i(vcc)", "print icc", f"let ptotal = {VCC}*icc", "print ptotal"]
out += power
out += [f"echo POWER {n} {kind} {par} $&p_{n}" for n, kind, par in names]
out += ["let psum = " + " + ".join(f"p_{n}" for n, _, _ in names), "print psum",
        "print v(vcop) v(vcon) v(efp) v(div_vbt) v(m1q) v(m1qb) v(s2q) v(s2qb) v(pllp) v(plln)", ".endc", ".end"]
open(sys.argv[2], "w").write("\n".join(out) + "\n")

"""Compare la netlist du schema et celle du PCB (doivent etre identiques)."""
import pcbnew, subprocess; from sx import parse, find
subprocess.run(["kicad-cli","sch","export","netlist","pulpy_stepper_node.kicad_sch","-o","/tmp/n.net"],capture_output=True)
r = parse(open("/tmp/n.net").read())[0]; N = {}
for n in find(find(r, "nets")[0], "net"):
    nm = find(n, "name")[0][1].strip('"')
    if "unconnected" in nm: continue
    for x in find(n, "node"): N[(find(x, "ref")[0][1].strip('"'), find(x, "pin")[0][1].strip('"'))] = nm.lstrip("/")
B = pcbnew.LoadBoard("pulpy_stepper_node.kicad_pcb"); Q = {(f.GetReference(), p.GetNumber()): p.GetNetname() for f in B.GetFootprints() for p in f.Pads() if p.GetNetname()}
D = [(k, N.get(k), Q.get(k)) for k in set(N) | set(Q) if N.get(k) != Q.get(k)]
print("broches : schema", len(N), "/ pcb", len(Q), "/ differences", D[:20])

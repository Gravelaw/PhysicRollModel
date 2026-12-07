"""Second round: targeted queries added after the first screening (and after Exa leads)."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lit
R2 = {
 "G-MAT-01": (["1235 aluminium Hopkinson Johnson-Cook", "8011 aluminium foil strain rate tension dynamic", "AA1100-H18 strain rate", "AA1050 H18 OR H14 OR H24 Johnson-Cook split Hopkinson",
               "ultrafine grained aluminium strain rate sensitivity accumulative roll bonding", "aluminium foil current collector strain rate constitutive model", "commercial purity aluminium high strain rate compression Hopkinson cold worked",
               "AA1200 OR AA1145 OR AA8079 OR AA8021 strain rate", "铝箔 应变率 动态拉伸 集流体", "1060 OR 1100 铝 霍普金森 本构"],
              [["alumin", "铝", "al foil", "aa1", "aa8", "1235", "8011", "1100", "1050", "1060"], ["strain rate", "strain-rate", "hopkinson", "应变率", "dynamic"]],
              ["1235", "8011", "1100", "1050", "1060", "8079", "h18", "foil", "cold", "johnson", "sensitivity", "ultrafine"]),
 "G-TH-01": (["oil spray cooling heat transfer coefficient experimental flat fan", "single phase oil jet impingement heat transfer coefficient correlation Prandtl", "kerosene jet impingement heat transfer", "rolling oil cooling capacity work roll heat transfer coefficient aluminium",
              "work roll cooling aluminium cold rolling mill heat transfer experiment coolant", "transformer oil OR lubricating oil spray cooling heat transfer coefficient correlation", "roll cooling aluminium rolling lubricant heat transfer coefficient laboratory rig"],
             [["oil", "kerosene", "lubricant", "coolant", "油"], ["heat transfer", "换热", "cooling"]],
             ["spray", "jet", "roll", "coefficient", "correlation", "alumin", "nozzle", "prandtl"]),
 "G-SH-01": (["winding of aluminium strip coil stress optimisation", "Simulation des Wickelns Aluminium", "aluminium foil coil winding stress model interlayer", "stack compression test foil radial modulus coil", "telescoping OR layer slip aluminium coil friction between layers",
              "aluminium coil winding residual stress flatness foil annealing"],
             [["alumin", "foil"], ["wind", "wound", "coil", "wickel", "stack"]],
             ["stress", "modulus", "radial", "interlayer", "friction", "pressure"]),
 "G-RG-01": (["Stribeck curve cold rolling aluminium foil friction speed model experiment", "aluminium foil rolling oil film thickness rolling speed viscosity reduction", "friction coefficient aluminium cold rolling model set-up speed roughness adaptation",
              "forward slip aluminium strip rolling speed measurement laser velocimeter friction", "inverse friction identification aluminium cold rolling mill data forward slip speed"],
             [["roll", "轧"], ["alumin", "foil", "铝"], ["friction", "slip", "film", "摩擦"]],
             ["speed", "stribeck", "measure", "velocim", "kerosene", "viscosity"]),
 "G-SF-01": (["pinhole aluminium foil thickness dependence number of pinholes per square metre", "aluminium foil 6 micron pinholes intermetallic particles size distribution", "thin gauge foil pinhole density inclusion filtration melt quality",
              "pinholes converter foil twin roll cast centreline segregation", "porosity aluminium foil gauge barrier permeability pinholes count thickness"],
             [["foil", "箔"], ["pinhole", "pin hole", "pin-hole", "poros", "针孔"]],
             ["alumin", "thickness", "gauge", "particle", "inclusion", "density", "count"]),
 "G-DY-01": (["aluminium foil mill chatter vibration marks", "aluminium cold rolling mill vibration measurement field test frequency", "foil rolling mill vertical vibration model speed", "chatter aluminium tandem cold mill can stock", "铝箔轧机 振纹", "铝带冷轧机 振动 测试"],
             [["roll", "轧", "mill"], ["alumin", "foil", "铝"], ["chatter", "vibrat", "振"]],
             ["frequency", "hz", "speed", "third", "measure"]),
 "G-TH-02": (["thermal crown aluminium foil rolling", "aluminium foil mill work roll temperature field thermal crown model measured", "work roll thermal profile aluminium cold mill coolant control transient", "roll thermal camber cold rolling aluminium identification flatness dynamic",
              "铝箔轧机 热凸度 模型", "铝箔 轧辊 温度场"],
             [["roll", "轧"], ["alumin", "foil", "铝"], ["thermal", "temperature", "热", "温度"]],
             ["crown", "camber", "transient", "time", "measur", "凸度"]),
 "G-RG-02": (["aluminium foil rolling force model measured", "铝箔 轧制压力 模型", "铝箔轧制力 计算 实测 双合", "foil rolling load Fleck Johnson model experiment comparison aluminium", "thin aluminium foil rolling finite element roll force validation mill data"],
             [["roll", "轧"], ["foil", "箔"]],
             ["force", "load", "压力", "轧制力", "measure", "model", "alumin"]),
}
out = {}
for gid, (qs, must, good) in R2.items():
    rows = []
    for qu in qs:
        rows += lit.openalex(qu, mode="full", per_page=40, pages=1, how="r2full:" + qu)
        rows += lit.openalex(qu, mode="ta", per_page=40, pages=1, how="r2ta:" + qu)
        rows += lit.crossref(qu, rows=30)
    n = len(rows)
    rows = lit.dedupe(rows)
    for r in rows:
        r["score"] = lit.score(r, must, good)
    rows.sort(key=lambda r: -r["score"])
    import csv
    with open(os.path.join(lit.RAW, gid + "_round2.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["score"] + lit.FIELDS, extrasaction="ignore"); w.writeheader()
        [w.writerow(r) for r in rows]
    on = [r for r in rows if r["score"] > 0]
    out[gid] = {"raw": n, "unique": len(rows), "on_subject": len(on)}
    print("==", gid, n, len(rows), len(on))
    for r in on[:26]:
        print(r["score"], r["year"], r["id"] or r["doi"], "|", r["title"][:125], "|", r["venue"][:25], "|", r["oa"])
json.dump(out, open(os.path.join(lit.RAW, "_stats_round2.json"), "w"), indent=1)

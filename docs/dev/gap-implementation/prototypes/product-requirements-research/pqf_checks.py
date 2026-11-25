"""Arithmetic behind the [computed] values of product-requirements-foil.md (standard library only)."""
import math

def red(seq):
    return [round(100*(1-b/a),1) for a,b in zip(seq,seq[1:])]

print("PQF-CN134 HV anode cold+foil passes mm:", red([7,4.4,2.8,1.8,1.2,0.8,0.58,0.42,0.3,0.21,0.15,0.11]))
print("  total 7->0.11:", round(100*(1-0.11/7),2), "true strain", round(math.log(7/0.11),2))
print("PQF-PTP 8011-H18 lidding um:", red([300,145,72,32]), "doubled 32->20:", red([32,20]))
print("PQF-CN101 lidding: 0.30->0.080 total", red([300,80]), "mean of two", round(100*(1-(80/300)**0.5),1), "; 80->38", red([80,38]), "; doubled 38->20", red([38,20]))
print("PQF-CN2023 8011 pharma mid values um:", red([170,125,85,57.5,29]))
print("PQF-CN2017 pharma: ", red([100,30,15]), red([150,50,25]))
print("PQF-CN102 double-zero:", red([300,140,70,38,13,5]), "printed 51.8 for last")
print("pouch stock CN2023: ", red([5.0,2.5,1.2,0.5]), "0.5->0.22", red([0.5,0.22]), "0.5->0.3", red([0.5,0.3]))
print("pouch stock tol +-0.005 on 0.22/0.30 mm: %", round(0.5/0.22,2), round(0.5/0.30,2))
print("tab: 3.5->0.4", red([3.5,0.4]), "2.0->0.1", red([2.0,0.1]), "mean/pass 3.5->0.4 in 4:", round(100*(1-(0.4/3.5)**(1/4)),1), "2.0->0.1 in 8:", round(100*(1-(0.1/2.0)**(1/8)),1))
print("HV anode last pass 18-35 % of 0.11 mm exit: entry", round(0.11/(1-0.18),3), round(0.11/(1-0.35),3))
kg=98.0665
for v in (1.4,1.7,2.0,2.6,2.2,2.8,1.5,1.9,2.3,2.5): print("burst", v, "kg/cm2 =", round(v*kg), "kPa")
print("500 g/25 mm =", round(0.5*9.80665,2), "N/25 mm =", round(0.5*9.80665*15/25,2), "N/15 mm; 250 g/25 mm =", round(0.25*9.80665,2), "N/25 mm")
print("7.0 N/15 mm =", round(7.0*25/15,1), "N/25 mm")
print("150-200 t =", round(150*9.80665), round(200*9.80665), "kN")
print("T/ZZB 1203: +-1.0 g/m2 on 13 um, 2.70 g/cm3:", round(100*1.0/(13*2.70),1), "%; on 10 um", round(100/(10*2.7),1), "; 16 um", round(100/(16*2.7),1))
print("IS 16011 thickness = W/27.1: density implied", 2.71)
print("8006 TRC: 156->280 MPa over 97 % red: strain", round(math.log(1/0.03),2), "slope MPa/unit strain", round((280-156)/math.log(1/0.03),1))
print("pinholes dual filter: 70 -> 18 per 1e4 m2 = per m2", 70/1e4, 18/1e4)
print("household Mullen 13 psi kPa", round(13*6.894757,1), " 15 ksi MPa", round(15*6.894757,1))
print("lidding speed effect: 168 -> 193 N/mm2 :", round(100*(193-168)/168,1), "%")
print("oven: 185->135 MPa", round(100*(185-135)/185,1), "% ; 235->145", round(100*(235-145)/235,1), "%")

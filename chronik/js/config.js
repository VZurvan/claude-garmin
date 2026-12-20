// Trainingschronik: deine Ziele und dein Plan
// Das ist die einzige Datei, die du anpassen musst. Die Werte hier sind Beispiele.
// Termine (Datum), HFmax und Kraft-Ziel lassen sich auch in der App unter "Einstellungen" ändern;
// diese Werte werden mit deinen Daten gespeichert, nicht hier.
const GOAL1={name:'Bergmarathon',km:42,hm:2500,h:7,date:''};  // Hauptziel: Distanz, Höhenmeter, geschätzte Stunden
const GOAL2={name:'Trail 30k',km:30,hm:1500,h:4.5};           // Nebenziel
const HFMAX_DEFAULT=190;  // maximale Herzfrequenz
const KRAFT_DEFAULT=2;    // Krafteinheiten pro Woche
const PLAN_START='2027-01-04';  // Montag der ersten Planwoche
// Musterplan, 24 Wochen: [Phase, Stunden, Höhenmeter, Schlüsseleinheit]. Wochen 17 bis 20 gelten als Spitzenblock.
const PLAN=[
['Übergang',5,600,'Lauf 1:30 h in Z2'],['Basis 1',6,800,'Lauf oder Skitour 1:45 h'],['Basis 1',6.5,900,'Lauf 2:00 h'],['Entlastung',4.5,500,'nur Z1/Z2, Kraft bleibt'],
['Basis 1',7,1000,'Skitour 2:15 h'],['Basis 1',7.5,1100,'Lauf 2:30 h / 16 km'],['Basis 1',8,1200,'Skitour 2:45 h'],['Entlastung',5,700,'locker'],
['Basis 2',8,1300,'Lauf 20 km + 1× bergab laufen'],['Basis 2',8.5,1400,'Lauf 3:00 h'],['Basis 2',9,1500,'Erstes B2B: 2:30 h + 1:15 h'],['Entlastung',6,800,'Fahrtspiel 5× 4 min Z3'],
['Aufbau',9.5,1600,'Lauf 22 km / 1.000 Hm, Verpflegung testen'],['Aufbau',10,1800,'B2B: 25 km + 10 km'],['Entlastung',6.5,1000,'locker'],['Aufbau',10.5,1900,'Lauf 27 km / 1.300 Hm'],
['Aufbau',11,2100,'B2B: 28 km / 1.500 Hm + 12 km'],['Entlastung',7,1100,'optional Testwettkampf 20 km'],['Spitze',11.5,2300,'Generalprobe 32 km / 1.700 Hm'],['Spitze',12,2400,'B2B 34 km / 1.800 Hm + 12 km / 600 Hm'],
['Spitze',10,2000,'Lauf 25 km / 1.400 Hm'],['Tapering',8,1500,'Lauf 20 km / 1.000 Hm, 3× 8 min Z3'],['Tapering',6,1000,'Lauf 14 km / 700 Hm, 4× 3 min Z4'],['Wettkampfwoche',3.5,300,'Wettkampf: Hauptziel']];

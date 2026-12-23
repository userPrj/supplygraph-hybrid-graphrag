// Neo4j AuraDB Free seed script for Project 2 (SupplyGraph)
CREATE CONSTRAINT entity_id IF NOT EXISTS FOR (e:Entity) REQUIRE e.id IS UNIQUE;

UNWIND [
  {id:'V-101', label:'Vendor', name:'Apex Precision Components'},
  {id:'V-204', label:'Vendor', name:'Nordic Freight Logistics'},
  {id:'V-309', label:'Vendor', name:'Quasar Cloud Security Ltd'},
  {id:'V-412', label:'Vendor', name:'Himalayan Industrial Supplies'},
  {id:'V-518', label:'Vendor', name:'Pacific Semiconductor Corp'},
  {id:'V-625', label:'Vendor', name:'Rheinland Packaging GmbH'},
  {id:'PLANT-A', label:'Plant', name:'Plant A (Dehradun)'},
  {id:'PLANT-B', label:'Plant', name:'Plant B (Pune)'},
  {id:'CNC-SENSOR', label:'Component', name:'CNC Servo Sensor Module'},
  {id:'KILN-LINE-2', label:'Asset', name:'Kiln Line 2'},
  {id:'CORRIDOR-EU-IN', label:'Route', name:'EU-India Freight Corridor'},
  {id:'CUSTOMS-HOLD', label:'Risk', name:'Customs Clearance Backlog'},
  {id:'SOC2-GAP', label:'Risk', name:'Unresolved SOC 2 Type II Exception'},
  {id:'SINGLE-SOURCE-RISK', label:'Risk', name:'Single-Source Concentration'},
  {id:'POLICY-FIN-10K', label:'Policy', name:'>$10k & Watchlist Escalation Policy'},
  {id:'VP-PROCUREMENT', label:'Role', name:'VP Procurement'},
  {id:'ISO-9001', label:'Standard', name:'ISO-9001'},
  {id:'ISO-14001', label:'Standard', name:'ISO-14001'}
] AS row
MERGE (e:Entity {id: row.id})
SET e.name = row.name, e.kind = row.label;

UNWIND [
  ['V-101','SUPPLIES','CNC-SENSOR'],
  ['V-101','DELIVERS_TO','PLANT-B'],
  ['V-101','CERTIFIED_BY','ISO-9001'],
  ['V-518','SECONDARY_SUPPLIER_FOR','CNC-SENSOR'],
  ['V-518','MITIGATES','SINGLE-SOURCE-RISK'],
  ['V-204','OPERATES','CORRIDOR-EU-IN'],
  ['CORRIDOR-EU-IN','FEEDS','PLANT-B'],
  ['CUSTOMS-HOLD','DISRUPTS','CORRIDOR-EU-IN'],
  ['V-309','HAS_RISK','SOC2-GAP'],
  ['SOC2-GAP','TRIGGERS','POLICY-FIN-10K'],
  ['POLICY-FIN-10K','REQUIRES_APPROVAL','VP-PROCUREMENT'],
  ['V-309','SERVICES','PLANT-A'],
  ['V-412','SUPPLIES','KILN-LINE-2'],
  ['KILN-LINE-2','LOCATED_AT','PLANT-A'],
  ['V-412','CERTIFIED_BY','ISO-14001'],
  ['V-625','DELIVERS_TO','PLANT-A'],
  ['V-625','CERTIFIED_BY','ISO-14001']
] AS t
MATCH (a:Entity {id: t[0]}), (b:Entity {id: t[2]})
MERGE (a)-[:REL {type: t[1]}]->(b);

MATCH (e:Entity) RETURN count(e) AS nodes;

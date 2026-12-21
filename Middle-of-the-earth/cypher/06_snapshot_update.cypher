// Upgrade the earlier 145-node, 637-edge project database in one statement.
// P1080 was retrieved for each of the 81 QIDs in wikidata_raw.json.
// Run only on the team's earlier graph. A new import already includes this change.
MATCH (n) WHERE n.wikidata_id IS NOT NULL
WITH collect(n) AS linked
WHERE size(linked) = 81 AND all(x IN linked WHERE x.wd_instance_of IS NOT NULL)
  AND all(qid IN ['Q10380801', 'Q1089103', 'Q1234661', 'Q1417506', 'Q14917772', 'Q15007', 'Q1632303', 'Q1641279', 'Q1646073', 'Q1752756', 'Q1764229', 'Q177329', 'Q177499', 'Q1781719', 'Q1798461', 'Q1800282', 'Q180322', 'Q185737', 'Q19852', 'Q1995792', 'Q20149', 'Q20152', 'Q202886', 'Q204274', 'Q206018', 'Q206324', 'Q2068026', 'Q206818', 'Q2069869', 'Q2070581', 'Q2071479', 'Q208426', 'Q213223', 'Q213480', 'Q213586', 'Q216489', 'Q216605', 'Q218562', 'Q218728', 'Q219473', 'Q219493', 'Q219498', 'Q219504', 'Q220110', 'Q223468', 'Q2249758', 'Q2266196', 'Q2281', 'Q2292830', 'Q2339170', 'Q2396866', 'Q2472094', 'Q2487902', 'Q2631743', 'Q2862943', 'Q308657', 'Q308659', 'Q308661', 'Q308813', 'Q3744329', 'Q46854', 'Q513414', 'Q5173143', 'Q559524', 'Q6667893', 'Q716565', 'Q717079', 'Q718380', 'Q719208', 'Q719736', 'Q724417', 'Q731638', 'Q7476340', 'Q748450', 'Q7515806', 'Q753773', 'Q754477', 'Q79734', 'Q901288', 'Q931519', 'Q982944'] WHERE any(x IN linked WHERE x.wikidata_id = qid))
MATCH (sam:Character {name:'Samwise Gamgee'})-[r:WIELDS {source:'wikidata', property:'P520'}]->(p:Artifact {name:'Phial of Galadriel'})
FOREACH (entity IN linked | SET entity.wd_universe_qids = ['Q81738'])
MERGE (sam)-[new:POSSESSED {source:'wikidata'}]->(p)
SET new += properties(r)
DELETE r
RETURN size(linked) AS updated_nodes;

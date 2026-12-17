CREATE CONSTRAINT slot_key FOR (e:Slot) REQUIRE e.key IS NODE KEY;
CREATE CONSTRAINT claim_key FOR (r:Claim) REQUIRE r.key IS NODE KEY;
CREATE CONSTRAINT state_epoch FOR (e:Slot) REQUIRE temporal.epoch(e.starts,e.ends) GROUP BY e.owner,e.item,e.track;
CREATE CONSTRAINT revision_epoch FOR (r:Claim) REQUIRE temporal.epoch(r.recorded,r.retired) GROUP BY r.slot;

CREATE (b:Thing {owner:'a',item:'bike'}), (l:Thing {owner:'a',item:'lamp'}), (x:Thing {owner:'b',item:'bike'});
MATCH (b:Thing {owner:'a',item:'bike'})
CREATE (b)-[:HAS_CHANGE]->(a:Slot {key:'s1',owner:b.owner,item:b.item,track:'condition',starts:1,ends:4})-[:VERSION]->(:Claim {key:'c1',slot:'s1',recorded:1,value:'broken'});
MATCH (b:Thing {owner:'a',item:'bike'}), (a:Slot {key:'s1'})
CREATE (b)-[:HAS_CHANGE]->(d:Slot {key:'s2',owner:b.owner,item:b.item,track:'condition',starts:4,ends:7})-[:VERSION]->(:Claim {key:'c2',slot:'s2',recorded:4,value:'fixed'})
CREATE (a)-[:PRECEDES]->(d);
MATCH (b:Thing {owner:'a',item:'bike'}), (d:Slot {key:'s2'})
CREATE (b)-[:HAS_CHANGE]->(e:Slot {key:'s3',owner:b.owner,item:b.item,track:'condition',starts:7})-[:VERSION]->(:Claim {key:'c3',slot:'s3',recorded:7,value:'fixed'})
CREATE (d)-[:PRECEDES]->(e);
MATCH (b:Thing {owner:'a',item:'bike'})
CREATE (b)-[:HAS_CHANGE]->(:Slot {key:'usage',owner:b.owner,item:b.item,track:'usage',starts:1})-[:VERSION]->(:Claim {key:'used',slot:'usage',recorded:1,value:'used'});
MATCH (b:Thing {owner:'a',item:'lamp'})
CREATE (b)-[:HAS_CHANGE]->(:Slot {key:'lamp',owner:b.owner,item:b.item,track:'condition',starts:1})-[:VERSION]->(:Claim {key:'lamp',slot:'lamp',recorded:1,value:'fixed'});
MATCH (b:Thing {owner:'b',item:'bike'})
CREATE (b)-[:HAS_CHANGE]->(:Slot {key:'other',owner:b.owner,item:b.item,track:'condition',starts:1})-[:VERSION]->(:Claim {key:'other',slot:'other',recorded:1,value:'new'});

// reject-overlap
CREATE (:Slot {key:'collision',owner:'a',item:'bike',track:'condition',starts:3,ends:5});

// reject-overlap
MATCH (s:Slot {key:'s2'}) CREATE (s)-[:VERSION]->(:Claim {key:'overlap',slot:s.key,recorded:6,value:'missing'});

// [["fixed"]]
MATCH (:Thing {owner:'a',item:'bike'})-[:HAS_CHANGE]->(e:Slot)-[:VERSION]->(r:Claim)
WHERE e.track='condition' AND e.starts<=5 AND (e.ends IS NULL OR 5<e.ends) AND r.recorded<=6 AND (r.retired IS NULL OR 6<r.retired)
RETURN r.value;

// []
MATCH (:Thing {owner:'a',item:'bike'})-[:HAS_CHANGE]->(s:Slot)-[:VERSION]->(old:Claim {key:'lamp'})
WHERE old.retired IS NULL AND old.slot=s.key AND s.track='condition'
SET old.retired=9
CREATE (s)-[:VERSION]->(r:Claim {key:'badlink',slot:s.key,recorded:9,value:'broken'})-[:SUPERSEDES]->(old)
RETURN r.key;

// []
MATCH (:Thing {owner:'a',item:'bike'})-[:HAS_CHANGE]->(s:Slot)-[:VERSION]->(old:Claim {key:'unknown'})
WHERE old.retired IS NULL AND old.slot=s.key AND s.track='condition'
SET old.retired=9
CREATE (s)-[:VERSION]->(r:Claim {key:'unknown-link',slot:s.key,recorded:9,value:'broken'})-[:SUPERSEDES]->(old)
RETURN r.key;

// [["c4","c2"]]
MATCH (:Thing {owner:'a',item:'bike'})-[:HAS_CHANGE]->(s:Slot)-[:VERSION]->(old:Claim {key:'c2'})
WHERE old.retired IS NULL AND old.slot=s.key AND s.track='condition' AND old.recorded<9
SET old.retired=9
CREATE (s)-[:VERSION]->(r:Claim {key:'c4',slot:s.key,recorded:9,value:'being fixed'})-[:SUPERSEDES]->(old)
CREATE (:Receipt {key:'shop'})-[:SUPPORTS]->(r)
RETURN r.key,old.key;

// []
MATCH (:Thing {owner:'a',item:'bike'})-[:HAS_CHANGE]->(s:Slot)-[:VERSION]->(old:Claim {key:'c2'})
WHERE old.retired IS NULL AND old.slot=s.key AND s.track='condition' AND old.recorded<10
SET old.retired=10
CREATE (s)-[:VERSION]->(r:Claim {key:'stale',slot:s.key,recorded:10,value:'broken'})-[:SUPERSEDES]->(old)
RETURN r.key;

// [["s1","s2","s3"]]
MATCH (a:Slot)-[:PRECEDES]->(b:Slot)-[:PRECEDES]->(c:Slot)
RETURN a.key,b.key,c.key;

// [["shop","being fixed","fixed"]]
MATCH (n:Receipt)-[:SUPPORTS]->(r:Claim)-[:SUPERSEDES]->(old:Claim)
RETURN n.key,r.value,old.value;

// [["c2","c4","shop"]]
MATCH (old:Claim)<-[:SUPERSEDES]-(r:Claim)<-[:SUPPORTS]-(n:Receipt)
RETURN old.key,r.key,n.key;

// [["broken"],["being fixed"],["fixed"]]
MATCH (:Thing {owner:'a',item:'bike'})-[:HAS_CHANGE]->(s:Slot)-[:VERSION]->(c:Claim)
WHERE s.track='condition' AND c.recorded<=9 AND (c.retired IS NULL OR 9<c.retired)
WITH s,c ORDER BY s.starts
RETURN c.value;

// [["fixed"]]
MATCH (:Thing {owner:'a',item:'bike'})-[:HAS_CHANGE]->(s:Slot)-[:VERSION]->(c:Claim)
WHERE s.track='condition' AND s.starts<=5 AND (s.ends IS NULL OR 5<s.ends)
AND c.recorded<=6 AND (c.retired IS NULL OR 6<c.retired)
RETURN c.value;

// [["being fixed"]]
MATCH (:Thing {owner:'a',item:'bike'})-[:HAS_CHANGE]->(s:Slot)-[:VERSION]->(c:Claim)
WHERE s.track='condition' AND s.starts<=5 AND (s.ends IS NULL OR 5<s.ends)
AND c.recorded<=9 AND (c.retired IS NULL OR 9<c.retired)
RETURN c.value;

// [["being fixed"]]
MATCH (:Thing {owner:'a',item:'bike'})-[:HAS_CHANGE]->(s:Slot)-[:VERSION]->(c:Claim)
WHERE s.track='condition' AND s.starts<=4 AND (s.ends IS NULL OR 4<s.ends)
AND c.recorded<=10 AND (c.retired IS NULL OR 10<c.retired)
RETURN c.value;

// [["fixed"]]
MATCH (:Thing {owner:'a',item:'bike'})-[:HAS_CHANGE]->(s:Slot)-[:VERSION]->(c:Claim)
WHERE s.track='condition' AND s.starts<=7 AND (s.ends IS NULL OR 7<s.ends)
AND c.recorded<=10 AND (c.retired IS NULL OR 10<c.retired)
RETURN c.value;

// [["broken"]]
MATCH (:Thing {owner:'a',item:'bike'})-[:HAS_CHANGE]->(s:Slot)-[:VERSION]->(c:Claim)
WHERE s.track='condition' AND s.starts<=3 AND (s.ends IS NULL OR 3<s.ends)
AND c.recorded<=10 AND (c.retired IS NULL OR 10<c.retired)
RETURN c.value;

// [["used"]]
MATCH (:Thing {owner:'a',item:'bike'})-[:HAS_CHANGE]->(s:Slot)-[:VERSION]->(c:Claim)
WHERE s.track='usage' AND s.starts<=5 AND (s.ends IS NULL OR 5<s.ends)
AND c.recorded<=10 AND (c.retired IS NULL OR 10<c.retired)
RETURN c.value;

// [["new"]]
MATCH (:Thing {owner:'b',item:'bike'})-[:HAS_CHANGE]->(s:Slot)-[:VERSION]->(c:Claim)
WHERE s.track='condition' AND s.starts<=5 AND (s.ends IS NULL OR 5<s.ends)
AND c.recorded<=10 AND (c.retired IS NULL OR 10<c.retired)
RETURN c.value;

// [["fixed"]]
MATCH (:Thing {owner:'a',item:'lamp'})-[:HAS_CHANGE]->(s:Slot)-[:VERSION]->(c:Claim)
WHERE s.track='condition' AND s.starts<=5 AND (s.ends IS NULL OR 5<s.ends)
AND c.recorded<=10 AND (c.retired IS NULL OR 10<c.retired)
RETURN c.value;

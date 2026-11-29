-- Broad text triage only. Hit != actuator, miss != irrelevant. No raw payload projection.
SELECT d.dataset_name,count(*) FILTER(WHERE r.payload_jsonb::text ~*
 '(actuat|attuator|servomotor|servo.motor|electric motor|motore elettric|harmonic drive|strain.wave|riduttor|variable stiffness|rigidit.{0,4}variabile|gripper|pneumatic cylinder|cilindro pneumatic)') lexical_hits,
 count(*) total
FROM research_staging.records r JOIN research_staging.datasets d ON d.id=r.dataset_id
GROUP BY 1 ORDER BY 1;

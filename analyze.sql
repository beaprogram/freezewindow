WITH settings(width) AS (VALUES (0), (1), (2)),
classified AS (
  SELECT d.day, d.winter, s.station, t.width,
         CASE WHEN o.low IS NOT NULL AND o.high IS NOT NULL
                   AND o.low <= o.high
                   AND o.low_flag = '' AND o.high_flag = '' THEN
           CASE WHEN o.low < -t.width AND o.high > t.width THEN 1 ELSE 0 END
         END AS event
  FROM calendar d CROSS JOIN stations s CROSS JOIN settings t
  LEFT JOIN observations o USING (station, day)
)
SELECT a.winter, a.width, count(*) AS expected,
       count(a.event) AS airport_known, coalesce(sum(a.event), 0) AS airport_events,
       count(b.event) AS coastal_known, coalesce(sum(b.event), 0) AS coastal_events,
       count(*) FILTER (WHERE a.event IS NOT NULL AND b.event IS NOT NULL) AS paired_known,
       count(*) FILTER (WHERE a.event = 1 AND b.event IS NOT NULL) AS paired_airport,
       count(*) FILTER (WHERE b.event = 1 AND a.event IS NOT NULL) AS paired_coastal,
       count(*) FILTER (WHERE a.event IS NOT NULL AND b.event IS NOT NULL AND a.event <> b.event) AS paired_disagree
FROM classified a JOIN classified b USING (day, width)
WHERE a.station = '8202251' AND b.station = '8205092'
GROUP BY a.winter, a.width
ORDER BY a.winter, a.width;

-- For one requested shift, show each coworker and the first rule they fail.
SELECT w.id, w.name, w.minutes,
       CASE
         WHEN t.worker_id IS NULL THEN 'Missing training'
         WHEN w.minutes + s.finish - s.start > w.max_minutes THEN 'Over hour budget'
         ELSE COALESCE((
             SELECT b.reason
             FROM busy b
             WHERE b.worker_id = w.id AND b.day = s.day
               AND b.start < s.finish AND s.start < b.finish
             ORDER BY b.reason LIMIT 1
         ), 'Eligible')
       END AS status
FROM shifts s
JOIN workload w ON w.id <> s.worker_id
LEFT JOIN training t ON t.worker_id = w.id AND t.role = s.role
WHERE s.id = ?
ORDER BY (status = 'Eligible') DESC, w.minutes, w.id;

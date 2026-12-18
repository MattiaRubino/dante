"""Calendar windows shared by History, Objective work and manual input."""

PLACED = """
    WITH self_subject AS (
        SELECT 'activity'::text AS kind, a.activity_ref AS ref, a.title AS title
          FROM dante.activity_intention AS a
         WHERE a.self_person_ref=:actor AND a.retired_at IS NULL
           AND NOT dante.is_self_recurring_occurrence_superseded(
               :actor,dante.get_self_materialized_activity_occurrence(:actor,a.activity_ref)
           )
        UNION ALL
        SELECT 'event', e.event_ref, e.title
          FROM dante.event_expectation AS e
         WHERE e.self_person_ref=:actor
        UNION ALL
        SELECT DISTINCT 'occurrence', o.occurrence_ref, COALESCE(e.title,'Occorrenza')
          FROM dante.schedule AS candidate
          JOIN dante.schedule_current_placement AS candidate_current
            ON candidate_current.scoped_owner_ref=candidate.schedule_ref
         CROSS JOIN LATERAL dante.get_self_occurrence(
             :actor,candidate.subject_native_ref
         ) AS o
     LEFT JOIN dante.list_self_routines(:actor) AS r
            ON r.routine_ref=o.source_native_ref
     LEFT JOIN dante.event_expectation AS e
            ON e.event_ref=o.source_native_ref AND e.self_person_ref=:actor
         WHERE (r.routine_ref IS NOT NULL OR e.event_ref IS NOT NULL)
           AND NOT o.skipped
           AND NOT dante.is_self_recurring_occurrence_superseded(:actor,o.occurrence_ref)
    ), placed AS (
        SELECT s.schedule_ref, owner.kind, owner.ref, owner.title,
               CASE p.temporal_form_code
                   WHEN 'date_span' THEN timezone(CAST(:zone AS text),lower(d.date_span)::timestamp)
                   WHEN 'floating_local' THEN timezone(CAST(:zone AS text),f.starts_local_at)
                   WHEN 'named_zone_local' THEN n.resolved_start_at
                   WHEN 'absolute' THEN z.starts_at
                   WHEN 'coarse_local_period' THEN timezone(CAST(:zone AS text),c.local_date::timestamp)
               END AS opens_at,
               COALESCE(n.resolved_end_at,z.ends_at) AS instant_end,
               CASE p.temporal_form_code
                   WHEN 'date_span' THEN upper(d.date_span)::timestamp
                   WHEN 'floating_local' THEN f.ends_local_at
                   WHEN 'named_zone_local' THEN timezone(
                       CAST(:zone AS text), n.resolved_end_at
                   )
                   WHEN 'absolute' THEN timezone(
                       CAST(:zone AS text), z.ends_at
                   )
                   WHEN 'coarse_local_period' THEN c.local_date::timestamp + interval '1 day'
               END AS end_key
          FROM self_subject AS owner
          JOIN dante.schedule AS s ON s.subject_native_ref=owner.ref
          JOIN dante.schedule_current_placement AS current
            ON current.scoped_owner_ref=s.schedule_ref
          JOIN dante.schedule_placement_state AS p
            ON p.material_state_ref=current.material_state_ref
           AND p.schedule_ref=s.schedule_ref
     LEFT JOIN dante.schedule_placement_date_state AS d
            ON d.material_state_ref=p.material_state_ref
     LEFT JOIN dante.schedule_placement_floating_local_state AS f
            ON f.material_state_ref=p.material_state_ref AND f.extent_code='interval'
     LEFT JOIN dante.schedule_placement_named_zone_state AS n
            ON n.material_state_ref=p.material_state_ref AND n.extent_code='interval'
     LEFT JOIN dante.schedule_placement_absolute_state AS z
            ON z.material_state_ref=p.material_state_ref AND z.extent_code='interval'
     LEFT JOIN dante.schedule_placement_coarse_local_period_state AS c
            ON c.material_state_ref=p.material_state_ref
     LEFT JOIN LATERAL dante.get_self_activity_schedule_roles(
         :actor, ARRAY[owner.ref]
     ) AS role ON owner.kind='activity' AND role.schedule_ref=s.schedule_ref
         WHERE (owner.kind <> 'activity' OR (
             role.role_code IS DISTINCT FROM 'planned'
             AND (role.role_code IS DISTINCT FROM 'envelope' OR NOT EXISTS (
                 SELECT 1 FROM dante.get_self_activity_schedule_roles(
                     :actor, ARRAY[owner.ref]
                 ) AS occupied WHERE occupied.role_code='interval'
             ))
         ))
           AND (owner.kind <> 'occurrence' OR s.schedule_ref=(
               SELECT candidate.schedule_ref
                 FROM dante.schedule AS candidate
                 JOIN dante.schedule_current_placement AS candidate_current
                   ON candidate_current.scoped_owner_ref=candidate.schedule_ref
                WHERE candidate.subject_native_ref=owner.ref
                ORDER BY candidate.schedule_ref
                LIMIT 1
           ))
    )
"""

BEGIN;

DO $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM public.mudras
        WHERE slug = 'samdamsha'
          AND id <> 21
    ) THEN
        RAISE EXCEPTION
            'Samdamsha already exists under a different catalogue ID.';
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM public.mudras
        WHERE id = 21
          AND (
              (name = 'Shanka' AND slug = 'shanka')
              OR (name = 'Samdamsha' AND slug = 'samdamsha')
          )
    ) THEN
        RAISE EXCEPTION
            'Catalogue ID 21 is not the expected Shanka/Samdamsha record.';
    END IF;
END
$$;

UPDATE public.recognition_results
SET feedback_details = COALESCE(feedback_details, '{}'::jsonb)
    || jsonb_build_object(
        'detected_mudra_name', 'Shanka',
        'detected_mudra_name_is_legacy', TRUE
    )
WHERE predicted_mudra_id = 21
  AND feedback_details->>'detected_mudra_name' IS NULL;

UPDATE public.mudras
SET name = 'Samdamsha',
    slug = 'samdamsha'
WHERE id = 21
  AND name = 'Shanka'
  AND slug = 'shanka';

COMMIT;

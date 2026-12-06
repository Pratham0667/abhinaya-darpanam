BEGIN;

ALTER TABLE public.recognition_results
    ADD COLUMN IF NOT EXISTS outcome TEXT;

UPDATE public.recognition_results AS rr
SET outcome = CASE
    WHEN rr.feedback_details->>'recognition_status' = 'no_hand_detected'
        THEN 'no_hand_detected'
    WHEN rr.feedback_details->>'recognition_status' = 'recognized'
         AND ps.mode = 'free_practice'
        THEN 'recognized'
    WHEN rr.feedback_details->>'recognition_status' = 'recognized'
         AND ps.mode = 'learning'
         AND ps.target_mudra_id IS NOT NULL
         AND rr.predicted_mudra_id = ps.target_mudra_id
        THEN 'correct'
    WHEN rr.feedback_details->>'recognition_status' = 'recognized'
         AND ps.mode = 'learning'
         AND ps.target_mudra_id IS NOT NULL
         AND rr.predicted_mudra_id IS NOT NULL
        THEN 'incorrect'
    ELSE 'uncertain'
END
FROM public.practice_sessions AS ps
WHERE ps.id = rr.session_id
  AND rr.outcome IS NULL;

ALTER TABLE public.recognition_results
    ALTER COLUMN outcome SET NOT NULL;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conrelid = 'public.recognition_results'::regclass
          AND conname = 'recognition_results_outcome_check'
    ) THEN
        ALTER TABLE public.recognition_results
            ADD CONSTRAINT recognition_results_outcome_check
            CHECK (
                outcome IN (
                    'correct',
                    'incorrect',
                    'uncertain',
                    'no_hand_detected',
                    'recognized'
                )
            );
    END IF;
END
$$;

COMMIT;

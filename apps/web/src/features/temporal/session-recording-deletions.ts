/** Local intent only. Both editor owners serialize this inside their atomic Save. */
export type SessionRecordingDeletions = Readonly<{
  expectedFingerprint: string;
  sessionRefs: readonly string[];
  notPerformed: readonly (string | null)[];
}>;

export const serializeRecordingDeletions = (
  value: SessionRecordingDeletions,
) => ({
  expected_fingerprint: value.expectedFingerprint,
  session_refs: value.sessionRefs,
  not_performed: value.notPerformed,
});

import { useCallback } from 'react';

import { ActualRealizationControls } from '../../../temporal/actual-realization-controls';
import { ObjectiveControls } from '../../../temporal/objective-controls';
import {
  createRemoteRealityObjectiveDataSource,
  type RealitySubjectKind,
} from '../../../temporal/remote-reality-objective-data-source';
import { useTimelineSnapshot } from '../../../temporal/use-timeline-snapshot';

export function TimelineInspectorReality({
  kind,
  subjectRef,
  eventRef,
}: Readonly<{
  kind: RealitySubjectKind;
  subjectRef: string;
  eventRef?: string | undefined;
}>) {
  const load = useCallback(
    () =>
      createRemoteRealityObjectiveDataSource(globalThis.fetch).getRealityMode(
        kind,
        subjectRef,
      ),
    [kind, subjectRef],
  );
  const parentKey =
    kind === 'occurrence' && eventRef ? `event:${eventRef}` : undefined;
  const snapshot = useTimelineSnapshot(
    `${kind}:${subjectRef}`,
    load,
    parentKey,
  );
  const failed = snapshot?.failed ?? false;
  const mode = failed ? null : snapshot?.value;

  return (
    <>
      {failed ? (
        <p role="alert">Verifica svolgimento non disponibile.</p>
      ) : null}
      {mode === 'review_on_end' ? (
        <div
          className="timeline-event-modal__reality"
          data-timeline-runtime-reality
        >
          <ActualRealizationControls
            kind={kind}
            subjectRef={subjectRef}
            compactReview
            showObjectives={false}
          />
        </div>
      ) : null}
      <ObjectiveControls
        kind={kind}
        subjectRef={subjectRef}
        parentKey={parentKey}
        validateOnConfirm
      />
    </>
  );
}

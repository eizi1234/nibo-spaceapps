import type { FatiguePrediction, SleepPrediction } from "@/types/astronaut";
import { cutoffLabel, horizonLabel, inputSourceLabel } from "@/lib/prediction-display";

export default function PredictionMetadata({ task }: { task: FatiguePrediction | SleepPrediction }) {
  return (
    <div className="mt-2 space-y-1 text-[11px] leading-relaxed text-ink-muted">
      <p className="font-semibold text-ink-secondary">{inputSourceLabel(task)}</p>
      {task.model_version && <p>Model: {task.model_version}</p>}
      <p>{horizonLabel(task.prediction_horizon)}</p>
      <p>Historical cutoff: {cutoffLabel(task)}</p>
      {task.input_source === "approved_history" && task.provenance.controlled_context && (
        <p>Terrestrial research record, separate from the synthetic mission indicators.</p>
      )}
    </div>
  );
}

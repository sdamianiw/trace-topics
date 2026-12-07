// Runs Langfuse's own code on recorded agent runs: observations -> stored transcript -> Topics text.
// Follows the live path at commit 3f5a1bec: worker/src/features/eventsDispatch/eventsDispatch.ts (JSON string IO
// parsed by parseJsonPrioritised, orderObservations, assembleTranscriptContext, stored as transcript v1) and
// worker/src/features/topics/summarizeAssembledTrace.ts (prepareAssembledTopicTranscript, renderStoredTopicText).
// stdin: one JSON object per line {id, observations:[{id,type,name,parent,start,end,input,output,level,statusMessage}]}
// stdout: one JSON object per line {id, version, hasContent, stored, text, response, threads}
import { orderObservations } from "LF/server/transcript/ordering";
import { assembleTranscriptContext } from "LF/server/transcript/context";
import {
  prepareAssembledTopicTranscript,
  renderStoredTopicText,
  TOPICS_TEXT_VERSION,
} from "LF/server/topics/render/model-input";
import { renderTranscript } from "LF/server/topics/render/renderer";
import { topicsTranscriptConfig } from "LF/server/topics/render/renderer-config";
import { parseJsonPrioritised } from "LF/utils/json";
import {
  toStoredTranscriptV1,
  fromStoredTranscriptV1,
  toStoredExecutionIssuesV1,
  fromStoredExecutionIssuesV1,
} from "LF/server/eventsDispatch/serialization";
import { traceTranscriptV1Schema } from "LF/server/eventsDispatch/versions/v1";
import * as readline from "node:readline";

// CAPPED=1 renders with the per-block caps of renderer-config.ts, which Topics overrides. Only a control.
const capped = process.env.CAPPED === "1";
const parse = (v: any) =>
  v == null ? null : (parseJsonPrioritised(typeof v === "string" ? v : JSON.stringify(v)) ?? null);

const rl = readline.createInterface({ input: process.stdin });
rl.on("line", (line) => {
  if (!line.trim()) return;
  const unit = JSON.parse(line);
  const traceId = "trace-" + unit.id;
  const observations = unit.observations.map((o: any) => ({
    id: o.id,
    traceId,
    parentObservationId: o.parent ?? null,
    startTime: new Date(o.start),
    endTime: new Date(o.end),
    type: o.type,
    name: o.name,
    input: parse(o.input),
    output: parse(o.output),
    metadata: o.metadata ?? {},
    level: o.level ?? "DEFAULT",
    statusMessage: o.statusMessage ?? null,
  }));
  observations.reverse(); // the database gives no order within a trace
  const context = assembleTranscriptContext(orderObservations(observations));
  const stored = JSON.stringify({
    schemaVersion: 1,
    transcript: context?.transcript ? toStoredTranscriptV1(context.transcript) : null,
    executionIssues: toStoredExecutionIssuesV1(context?.executionIssues ?? []),
    traceContext: { sessionId: null, traceTimestamp: new Date(0).toISOString(), environment: "default", traceName: null },
  });
  const inputs = traceTranscriptV1Schema.parse(JSON.parse(stored));
  const transcript = inputs.transcript === null ? null : fromStoredTranscriptV1(inputs.transcript);
  const issues = fromStoredExecutionIssuesV1(inputs.executionIssues);
  const projection = prepareAssembledTopicTranscript(transcript);
  let out: any = { id: unit.id, version: TOPICS_TEXT_VERSION, hasContent: projection.hasContent, stored: stored.length };
  if (transcript && projection.hasContent) {
    const { text, response } = capped
      ? renderTranscript(transcript, [], topicsTranscriptConfig)
      : renderStoredTopicText(transcript, issues);
    out = { ...out, text, response, threads: transcript.threads.length };
  }
  process.stdout.write(JSON.stringify(out) + "\n");
});

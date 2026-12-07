// Runs Langfuse's own code on recorded agent runs: observations -> transcript -> Topics text.
// Mirrors packages/shared/src/server/topics/trace-input.ts (sort, orderObservations, assembleTranscriptContext)
// and worker/src/features/topics/summarizeAssembledTrace.ts (prepareAssembledTopicTranscript, renderStoredTopicText).
// stdin: one JSON object per line {id, observations:[{id,type,name,start,end,input,output,level,statusMessage}]}
// stdout: one JSON object per line {id, text, response, hasContent, threads, messages}
import { orderObservations } from "LF/server/transcript/ordering";
import { assembleTranscriptContext } from "LF/server/transcript/context";
import {
  prepareAssembledTopicTranscript,
  renderStoredTopicText,
  TOPICS_TEXT_VERSION,
} from "LF/server/topics/render/model-input";
import { renderTranscript } from "LF/server/topics/render/renderer";
import { topicsTranscriptConfig } from "LF/server/topics/render/renderer-config";
import * as readline from "node:readline";

// CAPPED=1 renders with the per-block caps of renderer-config.ts, which Topics overrides. Only a control.
const capped = process.env.CAPPED === "1";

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
    input: o.input,
    output: o.output,
    metadata: {},
    level: o.level ?? "DEFAULT",
    statusMessage: o.statusMessage ?? null,
  }));
  observations.sort((a: any, b: any) => {
    const d = a.startTime.getTime() - b.startTime.getTime();
    if (d) return d;
    if (a.id === b.id) return 0;
    return a.id < b.id ? -1 : 1;
  });
  const context = assembleTranscriptContext(orderObservations(observations));
  const transcript = context?.transcript ?? null;
  const projection = prepareAssembledTopicTranscript(transcript);
  let out: any = { id: unit.id, version: TOPICS_TEXT_VERSION, hasContent: projection.hasContent };
  if (transcript && projection.hasContent) {
    const { text, response } = capped
      ? renderTranscript(transcript, [], topicsTranscriptConfig)
      : renderStoredTopicText(transcript, context?.executionIssues ?? []);
    out = {
      ...out,
      text,
      response,
      threads: transcript.threads.length,
      history: transcript.threads.map((t: any) => t.conversationHistory.length),
      messages: transcript.threads.map((t: any) =>
        t.currentTurn.messages.map((m: any) => [m.role, m.parts.map((p: any) => p.type)]),
      ),
    };
  }
  process.stdout.write(JSON.stringify(out) + "\n");
});

// Benchmark safety net: after CAP tool calls every further call is blocked, so a run ends softly instead of being killed.
export default function (pi: any) {
  let n = 0;
  const CAP = Number(process.env.BENCH_TOOL_CAP || 70);
  pi.on("tool_call", async () => {
    n += 1;
    if (n > CAP) return { block: true, reason: "Tool call limit reached. Stop now and write the final report." };
  });
}

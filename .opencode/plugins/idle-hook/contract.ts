import { Rpc } from "@opencode/plugin/rpc"

// Контракт idle-hook: серверная часть эмитит события, TUI-часть их рисует.
// Это клиентский канал — модель событий НЕ видит и в контекст они не попадают.
export const IdleHook = Rpc.define({
  id: "idle-hook",
  methods: {},
  events: {
    // Гейты стартовали: TUI открывает панель и сбрасывает предыдущий прогон.
    started: {
      schema: {
        type: "object",
        properties: {
          sessionID: { type: "string" },
          total: { type: "number" },
        },
        required: ["sessionID", "total"],
        additionalProperties: false,
      },
    },
    // Результат отдельного гейта (running → passed/failed). Компактно:
    // полный вывод гейта сюда НЕ кладём.
    gate: {
      schema: {
        type: "object",
        properties: {
          sessionID: { type: "string" },
          label: { type: "string" },
          status: { type: "string", enum: ["running", "passed", "failed"] },
          code: { type: "number" },
          durationMs: { type: "number" },
        },
        required: ["sessionID", "label", "status"],
        additionalProperties: false,
      },
    },
    // Прогон завершён (ok=false, если какой-то гейт упал и цикл прерван).
    finished: {
      schema: {
        type: "object",
        properties: {
          sessionID: { type: "string" },
          ok: { type: "boolean" },
        },
        required: ["sessionID", "ok"],
        additionalProperties: false,
      },
    },
  },
})

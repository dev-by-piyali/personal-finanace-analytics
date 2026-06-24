<script setup>
import { ref, nextTick, onMounted, onBeforeUnmount } from 'vue';
import { chatStream } from '../api.js';
import { PhPaperPlaneTilt, PhSparkle, PhUser } from '@phosphor-icons/vue';

const messages = ref([]);
const input = ref('');
const streaming = ref(false);
const sessionId = ref(null);
const scrollEl = ref(null);
const streamQueue = ref('');
const streamDone = ref(false);
let flushTimer = null;

const suggestions = [
  'How can I save more this month?',
  'Where am I overspending?',
  'Predict my next month expenses.',
  'Suggest a 50/30/20 budget for me.',
];

onMounted(() => {
  messages.value.push({
    role: 'ai',
    text: "Hi! I'm your AI finance assistant. I've already looked at your transactions — ask me anything about your spending, saving, or budgeting.",
  });
});

const scrollDown = async () => {
  await nextTick();
  if (scrollEl.value) scrollEl.value.scrollTop = scrollEl.value.scrollHeight;
};

const stopFlush = () => {
  if (flushTimer) {
    clearInterval(flushTimer);
    flushTimer = null;
  }
};

const startFlush = () => {
  if (flushTimer) return;
  flushTimer = setInterval(() => {
    const last = messages.value[messages.value.length - 1];
    if (!last || last.role !== 'ai') {
      stopFlush();
      return;
    }

    if (streamQueue.value.length > 0) {
      const step = Math.min(6, streamQueue.value.length);
      last.text += streamQueue.value.slice(0, step);
      streamQueue.value = streamQueue.value.slice(step);
      scrollDown();
      return;
    }

    if (streamDone.value) {
      streaming.value = false;
      stopFlush();
    }
  }, 50);
};

onBeforeUnmount(() => {
  stopFlush();
});

const send = (text) => {
  const msg = (text ?? input.value).trim();
  if (!msg || streaming.value) return;
  messages.value.push({ role: 'user', text: msg });
  messages.value.push({ role: 'ai', text: '' });
  input.value = '';
  streaming.value = true;
  streamQueue.value = '';
  streamDone.value = false;
  stopFlush();
  scrollDown();
  chatStream(msg, sessionId.value, {
    onDelta: (delta) => {
      streamQueue.value += delta;
      startFlush();
    },
    onDone: (sid) => {
      sessionId.value = sid;
      streamDone.value = true;
      startFlush();
    },
    onError: (err) => {
      stopFlush();
      streamQueue.value = '';
      streamDone.value = false;
      const last = messages.value[messages.value.length - 1];
      last.text = `⚠ ${err.message || 'Error connecting to assistant.'}`;
      streaming.value = false;
    },
  });
};
</script>

<template>
  <div class="space-y-6" data-testid="ai-chat-page">
    <div class="fade-up">
      <p class="text-xs uppercase tracking-[0.2em] text-muted mb-2">
        Smart Help
      </p>
      <h1
        class="text-4xl sm:text-5xl font-heading font-semibold tracking-tight"
      >
        AI Financial <span class="text-positive">Assistant</span>
      </h1>
      <p class="text-secondary mt-3 max-w-2xl">
        Ask anything about your money — grounded in your real transactions.
      </p>
    </div>

    <div
      class="card ml-glow p-0 overflow-hidden flex flex-col h-[68vh] fade-up"
      style="animation-delay: 80ms"
    >
      <div ref="scrollEl" class="flex-1 overflow-y-auto p-6 space-y-5">
        <div
          v-for="(m, i) in messages"
          :key="i"
          class="flex gap-3"
          :class="m.role === 'user' ? 'justify-end' : 'justify-start'"
        >
          <div
            v-if="m.role === 'ai'"
            class="w-8 h-8 rounded-full bg-surface-hover flex items-center justify-center shrink-0"
          >
            <PhSparkle size="14" weight="fill" class="text-warning" />
          </div>
          <div
            :class="
              m.role === 'user'
                ? 'bubble-user max-w-[80%]'
                : 'bubble-ai max-w-[80%] whitespace-pre-wrap'
            "
            :data-testid="`chat-msg-${m.role}`"
          >
            {{ m.text || (m.role === 'ai' && streaming ? '…' : '') }}
          </div>
          <div
            v-if="m.role === 'user'"
            class="w-8 h-8 rounded-full bg-brand flex items-center justify-center shrink-0"
          >
            <PhUser
              size="14"
              weight="bold"
              :style="{ color: 'var(--c-background)' }"
            />
          </div>
        </div>
      </div>

      <!-- Suggestions -->
      <div class="px-6 pb-4 flex flex-wrap gap-2">
        <button
          v-for="s in suggestions"
          :key="s"
          class="text-xs px-3 py-1.5 rounded-full border border-border text-secondary hover:bg-surface-hover hover:text-primary transition-colors"
          @click="send(s)"
          :data-testid="`chat-suggestion`"
        >
          {{ s }}
        </button>
      </div>

      <!-- Input -->
      <form
        class="flex gap-2 p-4 border-t border-border"
        @submit.prevent="send()"
      >
        <input
          v-model="input"
          class="input"
          placeholder="Ask about your money…"
          :disabled="streaming"
          data-testid="ai-chat-input"
        />
        <button
          type="submit"
          class="btn-primary"
          :disabled="streaming || !input.trim()"
          data-testid="ai-chat-send"
        >
          <div v-if="streaming" class="spinner mr-2"></div>
          <PhPaperPlaneTilt v-else size="16" weight="bold" class="mr-1" />
          Send
        </button>
      </form>
    </div>
  </div>
</template>

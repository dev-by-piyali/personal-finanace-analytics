<script setup>
import { ref, onMounted, provide } from 'vue';
import Sidebar from './components/Sidebar.vue';
import Dashboard from './components/Dashboard.vue';
import Transactions from './components/Transactions.vue';
import AiChat from './components/AiChat.vue';

const view = ref('dashboard');
const isDark = ref(false);
const refreshKey = ref(0);

const setView = (v) => {
  view.value = v;
};
const triggerRefresh = () => {
  refreshKey.value += 1;
};
provide('refresh', triggerRefresh);
provide('refreshKey', refreshKey);

const toggleTheme = () => {
  isDark.value = !isDark.value;
  document.documentElement.classList.toggle('dark', isDark.value);
  localStorage.setItem('app-theme', isDark.value ? 'dark' : 'light');
};

onMounted(() => {
  const saved = localStorage.getItem('app-theme');
  isDark.value = saved
    ? saved === 'dark'
    : window.matchMedia('(prefers-color-scheme: dark)').matches;
  document.documentElement.classList.toggle('dark', isDark.value);
});
</script>

<template>
  <div class="min-h-screen flex flex-col md:flex-row" data-testid="app-root">
    <Sidebar
      :current="view"
      :is-dark="isDark"
      @navigate="setView"
      @toggle-theme="toggleTheme"
    />
    <main class="flex-1 min-w-0">
      <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-10 py-8 md:py-12">
        <Dashboard v-if="view === 'dashboard'" />
        <Transactions v-else-if="view === 'transactions'" />
        <AiChat v-else-if="view === 'assistant'" />
      </div>
    </main>
  </div>
</template>

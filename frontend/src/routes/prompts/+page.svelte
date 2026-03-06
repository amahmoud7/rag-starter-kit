<script lang="ts">
  import { onMount } from "svelte";
  import api from "$api/client";
  import { Plus, Bookmark, Copy } from "lucide-svelte";

  let prompts: any[] = [];
  let loading = true;
  let showCreate = false;
  let newPrompt = { name: "", template: "", category: "search", is_shared: false };
  let filterCategory = "";

  onMount(async () => {
    await loadPrompts();
  });

  async function loadPrompts() {
    loading = true;
    try {
      prompts = await api.listPrompts(filterCategory || undefined);
    } catch (e) {
      console.error("Failed to load prompts", e);
    }
    loading = false;
  }

  async function createPrompt() {
    try {
      await api.createPrompt(newPrompt);
      showCreate = false;
      newPrompt = { name: "", template: "", category: "search", is_shared: false };
      await loadPrompts();
    } catch (e) {
      console.error("Failed to create prompt", e);
    }
  }

  async function usePrompt(id: string, template: string) {
    await navigator.clipboard.writeText(template);
    alert("Prompt copied to clipboard!");
  }

  $: if (filterCategory !== undefined) loadPrompts();
</script>

<div class="p-6">
  <div class="flex items-center justify-between mb-6">
    <h1 class="text-2xl font-bold text-brand-900 dark:text-white">Saved Prompts</h1>
    <button on:click={() => showCreate = true} class="btn-primary">
      <Plus class="w-4 h-4 mr-2" />
      New Prompt
    </button>
  </div>

  <div class="mb-6">
    <select bind:value={filterCategory} class="input w-48">
      <option value="">All Categories</option>
      <option value="search">Search</option>
      <option value="analyze">Analyze</option>
      <option value="summarize">Summarize</option>
      <option value="report">Report</option>
      <option value="review">Review</option>
      <option value="draft">Draft</option>
    </select>
  </div>

  {#if loading}
    <div class="text-center py-12"><p class="text-brand-500">Loading prompts...</p></div>
  {:else if prompts.length === 0}
    <div class="text-center py-12">
      <Bookmark class="w-12 h-12 mx-auto text-brand-300 mb-4" />
      <p class="text-brand-500">No saved prompts</p>
      <p class="text-sm text-brand-400 mt-2">Save frequently used prompts for quick access</p>
    </div>
  {:else}
    <div class="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
      {#each prompts as prompt}
        <div class="card p-4">
          <div class="flex items-start justify-between mb-2">
            <h3 class="font-medium text-brand-900 dark:text-white">{prompt.name}</h3>
            <span class="text-xs px-2 py-1 bg-brand-100 dark:bg-brand-700 rounded capitalize">
              {prompt.category}
            </span>
          </div>
          <p class="text-sm text-brand-500 line-clamp-3 mb-3">{prompt.template}</p>
          <div class="flex items-center justify-between">
            <span class="text-xs text-brand-400">Used {prompt.use_count} times</span>
            <button on:click={() => usePrompt(prompt.id, prompt.template)} class="btn-ghost text-xs">
              <Copy class="w-3 h-3 mr-1" />
              Copy
            </button>
          </div>
        </div>
      {/each}
    </div>
  {/if}
</div>

{#if showCreate}
  <div class="fixed inset-0 bg-black/50 flex items-center justify-center z-50" on:click|self={() => showCreate = false}>
    <div class="bg-white dark:bg-brand-800 rounded-xl p-6 w-full max-w-lg">
      <h2 class="text-xl font-bold text-brand-900 dark:text-white mb-4">Create Prompt</h2>
      <div class="space-y-4">
        <div>
          <label class="block text-sm font-medium text-brand-700 dark:text-brand-300 mb-1">Name</label>
          <input type="text" bind:value={newPrompt.name} class="input" placeholder="Document summary" />
        </div>
        <div>
          <label class="block text-sm font-medium text-brand-700 dark:text-brand-300 mb-1">Category</label>
          <select bind:value={newPrompt.category} class="input">
            <option value="search">Search</option>
            <option value="analyze">Analyze</option>
            <option value="summarize">Summarize</option>
            <option value="report">Report</option>
            <option value="review">Review</option>
            <option value="draft">Draft</option>
          </select>
        </div>
        <div>
          <label class="block text-sm font-medium text-brand-700 dark:text-brand-300 mb-1">Template</label>
          <textarea bind:value={newPrompt.template} class="input" rows="4" placeholder="Summarize the key points of this document..."></textarea>
        </div>
        <div class="flex items-center gap-2">
          <input type="checkbox" id="shared" bind:checked={newPrompt.is_shared} />
          <label for="shared" class="text-sm text-brand-700 dark:text-brand-300">Share with team</label>
        </div>
      </div>
      <div class="flex justify-end gap-3 mt-6">
        <button on:click={() => showCreate = false} class="btn-secondary">Cancel</button>
        <button on:click={createPrompt} class="btn-primary">Create</button>
      </div>
    </div>
  </div>
{/if}

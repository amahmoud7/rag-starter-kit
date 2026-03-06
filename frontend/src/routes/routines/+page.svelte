<script lang="ts">
  import { onMount } from "svelte";
  import api from "$api/client";
  import { Plus, Play, Trash2, Clock, Calendar } from "lucide-svelte";

  let routines: any[] = [];
  let loading = true;
  let showCreate = false;
  let newRoutine = { name: "", query: "", schedule_type: "daily", schedule_time: "09:00" };

  onMount(async () => {
    await loadRoutines();
  });

  async function loadRoutines() {
    loading = true;
    try {
      routines = await api.listRoutines();
    } catch (e) {
      console.error("Failed to load routines", e);
    }
    loading = false;
  }

  async function createRoutine() {
    try {
      await api.createRoutine(newRoutine);
      showCreate = false;
      newRoutine = { name: "", query: "", schedule_type: "daily", schedule_time: "09:00" };
      await loadRoutines();
    } catch (e) {
      console.error("Failed to create routine", e);
    }
  }

  async function runRoutine(id: string) {
    try {
      await api.runRoutine(id);
      alert("Routine started!");
    } catch (e) {
      console.error("Failed to run routine", e);
    }
  }
</script>

<div class="p-6">
  <div class="flex items-center justify-between mb-6">
    <h1 class="text-2xl font-bold text-brand-900 dark:text-white">Routines</h1>
    <button on:click={() => showCreate = true} class="btn-primary">
      <Plus class="w-4 h-4 mr-2" />
      New Routine
    </button>
  </div>

  {#if loading}
    <div class="text-center py-12"><p class="text-brand-500">Loading routines...</p></div>
  {:else if routines.length === 0}
    <div class="text-center py-12">
      <Calendar class="w-12 h-12 mx-auto text-brand-300 mb-4" />
      <p class="text-brand-500">No routines configured</p>
      <p class="text-sm text-brand-400 mt-2">Create automated queries that run on a schedule</p>
    </div>
  {:else}
    <div class="grid gap-4">
      {#each routines as routine}
        <div class="card p-4">
          <div class="flex items-center justify-between">
            <div>
              <h3 class="font-medium text-brand-900 dark:text-white">{routine.name}</h3>
              <p class="text-sm text-brand-500 mt-1">{routine.query}</p>
              <div class="flex items-center gap-4 mt-2 text-xs text-brand-400">
                <span class="flex items-center gap-1">
                  <Clock class="w-3 h-3" />
                  {routine.schedule_type} at {routine.schedule_time || "N/A"}
                </span>
                <span>Runs: {routine.run_count}</span>
              </div>
            </div>
            <div class="flex gap-2">
              <button on:click={() => runRoutine(routine.id)} class="btn-secondary">
                <Play class="w-4 h-4" />
              </button>
            </div>
          </div>
        </div>
      {/each}
    </div>
  {/if}
</div>

{#if showCreate}
  <div class="fixed inset-0 bg-black/50 flex items-center justify-center z-50" on:click|self={() => showCreate = false}>
    <div class="bg-white dark:bg-brand-800 rounded-xl p-6 w-full max-w-lg">
      <h2 class="text-xl font-bold text-brand-900 dark:text-white mb-4">Create Routine</h2>
      <div class="space-y-4">
        <div>
          <label class="block text-sm font-medium text-brand-700 dark:text-brand-300 mb-1">Name</label>
          <input type="text" bind:value={newRoutine.name} class="input" placeholder="Weekly document review" />
        </div>
        <div>
          <label class="block text-sm font-medium text-brand-700 dark:text-brand-300 mb-1">Query</label>
          <textarea bind:value={newRoutine.query} class="input" rows="3" placeholder="Show all documents where..."></textarea>
        </div>
        <div class="grid grid-cols-2 gap-4">
          <div>
            <label class="block text-sm font-medium text-brand-700 dark:text-brand-300 mb-1">Schedule</label>
            <select bind:value={newRoutine.schedule_type} class="input">
              <option value="daily">Daily</option>
              <option value="weekly">Weekly</option>
              <option value="monthly">Monthly</option>
            </select>
          </div>
          <div>
            <label class="block text-sm font-medium text-brand-700 dark:text-brand-300 mb-1">Time</label>
            <input type="time" bind:value={newRoutine.schedule_time} class="input" />
          </div>
        </div>
      </div>
      <div class="flex justify-end gap-3 mt-6">
        <button on:click={() => showCreate = false} class="btn-secondary">Cancel</button>
        <button on:click={createRoutine} class="btn-primary">Create</button>
      </div>
    </div>
  </div>
{/if}

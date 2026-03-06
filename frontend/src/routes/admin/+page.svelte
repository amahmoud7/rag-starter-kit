<script lang="ts">
  import { onMount } from "svelte";
  import api from "$api/client";
  import { Users, HardDrive, Download, Upload } from "lucide-svelte";

  let stats: any = null;
  let users: any[] = [];
  let backups: any[] = [];
  let loading = true;

  onMount(async () => {
    try {
      const [statsData, usersData, backupsData] = await Promise.all([
        fetch("/api/v1/admin/stats").then(r => r.json()).catch(() => null),
        fetch("/api/v1/admin/users").then(r => r.json()).catch(() => []),
        fetch("/api/v1/admin/backups").then(r => r.json()).catch(() => ({ backups: [] }))
      ]);
      stats = statsData;
      users = usersData;
      backups = backupsData.backups || [];
    } catch (e) {
      console.error("Failed to load admin data", e);
    }
    loading = false;
  });

  async function triggerBackup() {
    try {
      await fetch("/api/v1/admin/backup", { method: "POST" });
      alert("Backup started!");
    } catch (e) {
      console.error("Backup failed", e);
    }
  }
</script>

<div class="p-6">
  <h1 class="text-2xl font-bold text-brand-900 dark:text-white mb-6">Admin Panel</h1>

  {#if loading}
    <div class="text-center py-12"><p class="text-brand-500">Loading...</p></div>
  {:else}
    <div class="grid gap-6 md:grid-cols-2 lg:grid-cols-3 mb-8">
      <div class="card p-6">
        <div class="flex items-center gap-4">
          <div class="p-3 bg-primary-100 dark:bg-primary-900 rounded-lg">
            <Users class="w-6 h-6 text-primary-600 dark:text-primary-400" />
          </div>
          <div>
            <p class="text-2xl font-bold text-brand-900 dark:text-white">{stats?.users || 0}</p>
            <p class="text-sm text-brand-500">Total Users</p>
          </div>
        </div>
      </div>
      
      <div class="card p-6">
        <div class="flex items-center gap-4">
          <div class="p-3 bg-green-100 dark:bg-green-900 rounded-lg">
            <HardDrive class="w-6 h-6 text-green-600 dark:text-green-400" />
          </div>
          <div>
            <p class="text-2xl font-bold text-brand-900 dark:text-white">{stats?.storage?.total_files || 0}</p>
            <p class="text-sm text-brand-500">Documents ({stats?.storage?.total_size_mb || 0} MB)</p>
          </div>
        </div>
      </div>
      
      <div class="card p-6">
        <div class="flex items-center gap-4">
          <div class="p-3 bg-amber-100 dark:bg-amber-900 rounded-lg">
            <Download class="w-6 h-6 text-amber-600 dark:text-amber-400" />
          </div>
          <div>
            <p class="text-2xl font-bold text-brand-900 dark:text-white">{backups.length}</p>
            <p class="text-sm text-brand-500">Backups Available</p>
          </div>
        </div>
      </div>
    </div>

    <div class="grid gap-6 lg:grid-cols-2">
      <div class="card">
        <div class="p-4 border-b border-brand-200 dark:border-brand-700 flex items-center justify-between">
          <h2 class="font-semibold text-brand-900 dark:text-white">Users</h2>
        </div>
        <div class="divide-y divide-brand-200 dark:divide-brand-700">
          {#each users as user}
            <div class="p-4 flex items-center justify-between">
              <div>
                <p class="font-medium text-brand-900 dark:text-white">{user.full_name}</p>
                <p class="text-sm text-brand-500">{user.email}</p>
              </div>
              <span class="text-xs px-2 py-1 bg-brand-100 dark:bg-brand-700 rounded capitalize">{user.role}</span>
            </div>
          {:else}
            <p class="p-4 text-brand-500">No users found</p>
          {/each}
        </div>
      </div>

      <div class="card">
        <div class="p-4 border-b border-brand-200 dark:border-brand-700 flex items-center justify-between">
          <h2 class="font-semibold text-brand-900 dark:text-white">Backups</h2>
          <button on:click={triggerBackup} class="btn-primary text-sm">
            <Upload class="w-4 h-4 mr-1" />
            New Backup
          </button>
        </div>
        <div class="divide-y divide-brand-200 dark:divide-brand-700">
          {#each backups as backup}
            <div class="p-4">
              <p class="font-medium text-brand-900 dark:text-white">{backup.name}</p>
            </div>
          {:else}
            <p class="p-4 text-brand-500">No backups available</p>
          {/each}
        </div>
      </div>
    </div>
  {/if}
</div>

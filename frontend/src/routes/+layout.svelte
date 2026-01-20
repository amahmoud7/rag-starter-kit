<script lang="ts">
  import "../app.css";
  import { onMount } from "svelte";
  import { goto } from "$app/navigation";
  import { page } from "$app/stores";
  import { auth, isAuthenticated, currentUser } from "$stores/auth";
  import { 
    MessageSquare, 
    FolderOpen, 
    Calendar, 
    Bookmark,
    Settings,
    LogOut,
    Scale,
    Menu,
    X
  } from "lucide-svelte";

  let sidebarOpen = true;

  const navItems = [
    { href: "/chat", label: "Chat", icon: MessageSquare },
    { href: "/library", label: "Library", icon: FolderOpen },
    { href: "/routines", label: "Routines", icon: Calendar },
    { href: "/prompts", label: "Prompts", icon: Bookmark },
  ];

  onMount(async () => {
    if ($auth.token) {
      await auth.loadUser();
    }
  });

  function handleLogout() {
    auth.logout();
    goto("/auth/login");
  }

  $: isAuthPage = $page.url.pathname.startsWith("/auth");
</script>

<div class="h-full flex">
  {#if !isAuthPage && $isAuthenticated}
    <!-- Sidebar -->
    <aside 
      class="flex flex-col w-64 bg-white dark:bg-legal-800 border-r border-legal-200 dark:border-legal-700 transition-all"
      class:hidden={!sidebarOpen}
      class:md:flex={true}
    >
      <!-- Logo -->
      <div class="flex items-center gap-2 px-4 py-4 border-b border-legal-200 dark:border-legal-700">
        <Scale class="w-8 h-8 text-primary-600" />
        <span class="text-lg font-semibold text-legal-900 dark:text-white">Legal RAG</span>
      </div>

      <!-- Navigation -->
      <nav class="flex-1 p-4 space-y-1">
        {#each navItems as item}
          <a 
            href={item.href}
            class="sidebar-item"
            class:active={$page.url.pathname.startsWith(item.href)}
          >
            <svelte:component this={item.icon} class="w-5 h-5" />
            {item.label}
          </a>
        {/each}
      </nav>

      <!-- User section -->
      <div class="p-4 border-t border-legal-200 dark:border-legal-700">
        {#if $currentUser}
          <div class="flex items-center gap-3 mb-3">
            <div class="w-8 h-8 rounded-full bg-primary-100 dark:bg-primary-900 flex items-center justify-center">
              <span class="text-sm font-medium text-primary-700 dark:text-primary-300">
                {$currentUser.full_name[0].toUpperCase()}
              </span>
            </div>
            <div class="flex-1 min-w-0">
              <p class="text-sm font-medium text-legal-900 dark:text-white truncate">
                {$currentUser.full_name}
              </p>
              <p class="text-xs text-legal-500 dark:text-legal-400 capitalize">
                {$currentUser.role}
              </p>
            </div>
          </div>
        {/if}
        
        <div class="flex gap-2">
          {#if $currentUser?.role === "admin"}
            <a href="/admin" class="btn-ghost flex-1 justify-center">
              <Settings class="w-4 h-4" />
            </a>
          {/if}
          <button on:click={handleLogout} class="btn-ghost flex-1 justify-center">
            <LogOut class="w-4 h-4" />
          </button>
        </div>
      </div>
    </aside>

    <!-- Mobile menu button -->
    <button 
      class="md:hidden fixed top-4 left-4 z-50 p-2 rounded-lg bg-white dark:bg-legal-800 shadow-lg"
      on:click={() => sidebarOpen = !sidebarOpen}
    >
      {#if sidebarOpen}
        <X class="w-5 h-5" />
      {:else}
        <Menu class="w-5 h-5" />
      {/if}
    </button>
  {/if}

  <!-- Main content -->
  <main class="flex-1 overflow-auto">
    <slot />
  </main>
</div>

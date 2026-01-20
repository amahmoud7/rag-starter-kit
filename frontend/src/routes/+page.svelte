<script lang="ts">
  import { onMount } from "svelte";
  import { goto } from "$app/navigation";
  import { isAuthenticated } from "$stores/auth";

  onMount(() => {
    // Redirect based on auth state
    if ($isAuthenticated) {
      goto("/chat");
    } else {
      goto("/auth/login");
    }
  });
</script>

<div class="h-full flex items-center justify-center">
  <div class="animate-pulse">
    <p class="text-legal-500">Loading...</p>
  </div>
</div>

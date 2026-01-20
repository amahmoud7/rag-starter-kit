<script lang="ts">
  import { goto } from "$app/navigation";
  import { auth } from "$stores/auth";
  import { Scale, Mail, Lock } from "lucide-svelte";

  let email = "";
  let password = "";
  let error = "";
  let loading = false;

  async function handleSubmit() {
    error = "";
    loading = true;

    const success = await auth.login(email, password);
    loading = false;

    if (success) {
      goto("/chat");
    } else {
      error = "Invalid email or password";
    }
  }
</script>

<div class="min-h-full flex items-center justify-center py-12 px-4 sm:px-6 lg:px-8">
  <div class="max-w-md w-full space-y-8">
    <!-- Header -->
    <div class="text-center">
      <div class="flex justify-center">
        <Scale class="w-12 h-12 text-primary-600" />
      </div>
      <h2 class="mt-4 text-3xl font-bold text-legal-900 dark:text-white">
        Legal RAG System
      </h2>
      <p class="mt-2 text-sm text-legal-600 dark:text-legal-400">
        Sign in to your account
      </p>
    </div>

    <!-- Form -->
    <form class="mt-8 space-y-6" on:submit|preventDefault={handleSubmit}>
      {#if error}
        <div class="bg-red-50 dark:bg-red-900/20 text-red-700 dark:text-red-400 px-4 py-3 rounded-lg text-sm">
          {error}
        </div>
      {/if}

      <div class="space-y-4">
        <div>
          <label for="email" class="block text-sm font-medium text-legal-700 dark:text-legal-300 mb-1">
            Email address
          </label>
          <div class="relative">
            <Mail class="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-legal-400" />
            <input
              id="email"
              type="email"
              bind:value={email}
              required
              class="input pl-10"
              placeholder="you@example.com"
            />
          </div>
        </div>

        <div>
          <label for="password" class="block text-sm font-medium text-legal-700 dark:text-legal-300 mb-1">
            Password
          </label>
          <div class="relative">
            <Lock class="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-legal-400" />
            <input
              id="password"
              type="password"
              bind:value={password}
              required
              class="input pl-10"
              placeholder="Enter your password"
            />
          </div>
        </div>
      </div>

      <button
        type="submit"
        disabled={loading}
        class="btn-primary w-full py-3"
      >
        {#if loading}
          Signing in...
        {:else}
          Sign in
        {/if}
      </button>

      <p class="text-center text-sm text-legal-600 dark:text-legal-400">
        Don't have an account?
        <a href="/auth/register" class="font-medium text-primary-600 hover:text-primary-500">
          Register
        </a>
      </p>
    </form>
  </div>
</div>

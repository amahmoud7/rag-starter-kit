<script lang="ts">
  import { onMount } from "svelte";
  import { chatStore } from "$stores/chat";
  import { Plus, Send, Trash2, FileText, Table } from "lucide-svelte";

  let messageInput = "";
  let messagesContainer: HTMLDivElement;

  onMount(() => {
    chatStore.loadChats();
  });

  async function handleNewChat() {
    await chatStore.createChat();
  }

  async function handleSendMessage() {
    if (!messageInput.trim()) return;
    
    const content = messageInput;
    messageInput = "";
    
    await chatStore.sendMessage(content);
    
    // Scroll to bottom
    if (messagesContainer) {
      messagesContainer.scrollTop = messagesContainer.scrollHeight;
    }
  }

  async function handleSelectChat(chat: any) {
    await chatStore.loadChat(chat.id);
  }

  async function handleDeleteChat(chatId: string) {
    if (confirm("Delete this chat?")) {
      await chatStore.deleteChat(chatId);
    }
  }

  function handleKeyDown(event: KeyboardEvent) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      handleSendMessage();
    }
  }

  function formatDate(dateStr: string) {
    return new Date(dateStr).toLocaleDateString();
  }
</script>

<div class="h-full flex">
  <!-- Chat list sidebar -->
  <div class="w-64 border-r border-legal-200 dark:border-legal-700 flex flex-col">
    <div class="p-4">
      <button on:click={handleNewChat} class="btn-primary w-full">
        <Plus class="w-4 h-4 mr-2" />
        New Chat
      </button>
    </div>
    
    <div class="flex-1 overflow-y-auto">
      {#each $chatStore.chats as chat}
        <button
          class="w-full px-4 py-3 text-left hover:bg-legal-50 dark:hover:bg-legal-700 border-b border-legal-100 dark:border-legal-700 group {$chatStore.currentChat?.id === chat.id ? 'bg-primary-50 dark:bg-primary-900/20' : ''}"
          on:click={() => handleSelectChat(chat)}
        >
          <div class="flex items-center justify-between">
            <span class="text-sm font-medium text-legal-900 dark:text-white truncate">
              {chat.title || "New Chat"}
            </span>
            <button
              class="opacity-0 group-hover:opacity-100 text-legal-400 hover:text-red-500"
              on:click|stopPropagation={() => handleDeleteChat(chat.id)}
            >
              <Trash2 class="w-4 h-4" />
            </button>
          </div>
          <span class="text-xs text-legal-500">
            {formatDate(chat.created_at)}
          </span>
        </button>
      {/each}
    </div>
  </div>

  <!-- Chat area -->
  <div class="flex-1 flex flex-col">
    {#if $chatStore.currentChat}
      <!-- Messages -->
      <div bind:this={messagesContainer} class="flex-1 overflow-y-auto p-4 space-y-4">
        {#each $chatStore.currentChat.messages || [] as message}
          <div class="flex {message.role === 'user' ? 'justify-end' : 'justify-start'}">
            <div class="max-w-2xl {message.role === 'user' ? 'bg-primary-600 text-white' : 'bg-white dark:bg-legal-700 border border-legal-200 dark:border-legal-600'} rounded-lg px-4 py-3">
              <p class="whitespace-pre-wrap">{message.content}</p>
              
              <!-- Sources -->
              {#if message.sources?.length}
                <div class="mt-3 pt-3 border-t {message.role === 'user' ? 'border-primary-500' : 'border-legal-200 dark:border-legal-600'}">
                  <p class="text-xs font-medium mb-2 {message.role === 'user' ? 'text-primary-200' : 'text-legal-500'}">
                    Sources:
                  </p>
                  {#each message.sources as source}
                    <div class="flex items-center gap-2 text-xs {message.role === 'user' ? 'text-primary-200' : 'text-legal-500'}">
                      <FileText class="w-3 h-3" />
                      {source.document_name}
                    </div>
                  {/each}
                </div>
              {/if}
              
              <!-- Query results table -->
              {#if message.query_result?.results?.length}
                <div class="mt-3 overflow-x-auto">
                  <table class="min-w-full text-xs">
                    <thead>
                      <tr>
                        {#each message.query_result.columns as col}
                          <th class="px-2 py-1 text-left font-medium">{col}</th>
                        {/each}
                      </tr>
                    </thead>
                    <tbody>
                      {#each message.query_result.results.slice(0, 10) as row}
                        <tr>
                          {#each message.query_result.columns as col}
                            <td class="px-2 py-1 border-t">{row[col]}</td>
                          {/each}
                        </tr>
                      {/each}
                    </tbody>
                  </table>
                  {#if message.query_result.total_count > 10}
                    <p class="text-xs text-legal-500 mt-2">
                      Showing 10 of {message.query_result.total_count} results
                    </p>
                  {/if}
                </div>
              {/if}
            </div>
          </div>
        {/each}
        
        {#if $chatStore.sending}
          <div class="flex justify-start">
            <div class="bg-white dark:bg-legal-700 rounded-lg px-4 py-3 border border-legal-200 dark:border-legal-600">
              <div class="flex items-center gap-2 text-legal-500">
                <div class="animate-pulse">Thinking...</div>
              </div>
            </div>
          </div>
        {/if}
      </div>

      <!-- Input -->
      <div class="border-t border-legal-200 dark:border-legal-700 p-4">
        <div class="flex gap-2">
          <textarea
            bind:value={messageInput}
            on:keydown={handleKeyDown}
            placeholder="Ask about your documents..."
            rows="2"
            class="input flex-1 resize-none"
          />
          <button
            on:click={handleSendMessage}
            disabled={!messageInput.trim() || $chatStore.sending}
            class="btn-primary px-4"
          >
            <Send class="w-5 h-5" />
          </button>
        </div>
      </div>
    {:else}
      <div class="flex-1 flex items-center justify-center">
        <div class="text-center">
          <p class="text-legal-500 dark:text-legal-400 mb-4">
            Select a chat or start a new conversation
          </p>
          <button on:click={handleNewChat} class="btn-primary">
            <Plus class="w-4 h-4 mr-2" />
            New Chat
          </button>
        </div>
      </div>
    {/if}
  </div>
</div>

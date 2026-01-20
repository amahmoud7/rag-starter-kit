<script lang="ts">
  import { onMount } from "svelte";
  import { documentStore } from "$stores/documents";
  import { Upload, FileText, Trash2, Search, Grid, List } from "lucide-svelte";

  let viewMode: "grid" | "list" = "grid";
  let searchQuery = "";
  let filterType = "";
  let showUpload = false;
  let uploadFile: File | null = null;
  let uploadType = "other";
  let uploadDescription = "";
  let uploadTags = "";

  onMount(() => {
    documentStore.loadDocuments();
  });

  async function handleUpload() {
    if (!uploadFile) return;
    await documentStore.uploadDocument(uploadFile, uploadType, uploadDescription, uploadTags);
    uploadFile = null;
    uploadType = "other";
    uploadDescription = "";
    uploadTags = "";
    showUpload = false;
  }

  async function handleDelete(docId: string) {
    if (confirm("Delete this document?")) {
      await documentStore.deleteDocument(docId);
    }
  }

  function handleFileSelect(event: Event) {
    const input = event.target as HTMLInputElement;
    if (input.files?.length) {
      uploadFile = input.files[0];
    }
  }

  function formatFileSize(bytes: number): string {
    if (bytes < 1024) return bytes + " B";
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " KB";
    return (bytes / (1024 * 1024)).toFixed(1) + " MB";
  }

  function formatDate(dateStr: string): string {
    return new Date(dateStr).toLocaleDateString();
  }

  $: filteredDocs = $documentStore.documents.filter(doc => {
    const matchesSearch = !searchQuery || doc.name.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesType = !filterType || doc.document_type === filterType;
    return matchesSearch && matchesType;
  });
</script>

<div class="p-6">
  <div class="flex items-center justify-between mb-6">
    <h1 class="text-2xl font-bold text-legal-900 dark:text-white">Document Library</h1>
    <button on:click={() => showUpload = true} class="btn-primary">
      <Upload class="w-4 h-4 mr-2" />
      Upload Document
    </button>
  </div>

  <div class="flex gap-4 mb-6">
    <div class="relative flex-1">
      <Search class="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-legal-400" />
      <input type="text" bind:value={searchQuery} placeholder="Search documents..." class="input pl-10" />
    </div>
    <select bind:value={filterType} class="input w-48">
      <option value="">All Types</option>
      <option value="contract">Contracts</option>
      <option value="case_file">Case Files</option>
      <option value="corporate">Corporate</option>
      <option value="compliance">Compliance</option>
      <option value="other">Other</option>
    </select>
    <div class="flex gap-1">
      <button class="btn-ghost" class:bg-legal-200={viewMode === 'grid'} on:click={() => viewMode = 'grid'}>
        <Grid class="w-5 h-5" />
      </button>
      <button class="btn-ghost" class:bg-legal-200={viewMode === 'list'} on:click={() => viewMode = 'list'}>
        <List class="w-5 h-5" />
      </button>
    </div>
  </div>

  {#if $documentStore.loading}
    <div class="text-center py-12"><p class="text-legal-500">Loading documents...</p></div>
  {:else if filteredDocs.length === 0}
    <div class="text-center py-12">
      <FileText class="w-12 h-12 mx-auto text-legal-300 mb-4" />
      <p class="text-legal-500">No documents found</p>
    </div>
  {:else}
    <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
      {#each filteredDocs as doc}
        <div class="card p-4 hover:shadow-md transition-shadow">
          <div class="flex items-start justify-between mb-3">
            <FileText class="w-8 h-8 text-primary-500" />
            <button on:click={() => handleDelete(doc.id)} class="text-legal-400 hover:text-red-500">
              <Trash2 class="w-4 h-4" />
            </button>
          </div>
          <h3 class="font-medium text-legal-900 dark:text-white truncate mb-1">{doc.name}</h3>
          <p class="text-xs text-legal-500 mb-2">{formatFileSize(doc.file_size)}</p>
          <div class="flex items-center justify-between">
            <span class="text-xs px-2 py-1 bg-legal-100 dark:bg-legal-700 rounded capitalize">
              {doc.document_type.replace('_', ' ')}
            </span>
            <span class="text-xs text-legal-400">{formatDate(doc.created_at)}</span>
          </div>
        </div>
      {/each}
    </div>
  {/if}
</div>

{#if showUpload}
  <div class="fixed inset-0 bg-black/50 flex items-center justify-center z-50" on:click|self={() => showUpload = false}>
    <div class="bg-white dark:bg-legal-800 rounded-xl p-6 w-full max-w-md">
      <h2 class="text-xl font-bold text-legal-900 dark:text-white mb-4">Upload Document</h2>
      <div class="space-y-4">
        <div>
          <label class="block text-sm font-medium text-legal-700 dark:text-legal-300 mb-1">File</label>
          <input type="file" on:change={handleFileSelect} accept=".pdf,.docx,.doc,.txt" class="input" />
        </div>
        <div>
          <label class="block text-sm font-medium text-legal-700 dark:text-legal-300 mb-1">Type</label>
          <select bind:value={uploadType} class="input">
            <option value="contract">Contract</option>
            <option value="case_file">Case File</option>
            <option value="corporate">Corporate</option>
            <option value="compliance">Compliance</option>
            <option value="other">Other</option>
          </select>
        </div>
        <div>
          <label class="block text-sm font-medium text-legal-700 dark:text-legal-300 mb-1">Description</label>
          <textarea bind:value={uploadDescription} class="input" rows="2" placeholder="Optional description"></textarea>
        </div>
        <div>
          <label class="block text-sm font-medium text-legal-700 dark:text-legal-300 mb-1">Tags</label>
          <input type="text" bind:value={uploadTags} class="input" placeholder="Comma-separated tags" />
        </div>
      </div>
      <div class="flex justify-end gap-3 mt-6">
        <button on:click={() => showUpload = false} class="btn-secondary">Cancel</button>
        <button on:click={handleUpload} disabled={!uploadFile || $documentStore.uploading} class="btn-primary">
          {#if $documentStore.uploading}Uploading...{:else}Upload{/if}
        </button>
      </div>
    </div>
  </div>
{/if}

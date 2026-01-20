export interface User {
	id: string;
	email: string;
	full_name: string;
	role: 'admin' | 'lawyer' | 'paralegal';
	is_active: boolean;
	created_at: string;
}

export interface Token {
	access_token: string;
	token_type: string;
	expires_in: number;
}

export interface Document {
	id: string;
	user_id: string;
	name: string;
	document_type: string;
	file_path: string;
	file_size: number;
	mime_type: string;
	chunk_count: number;
	is_indexed: boolean;
	metadata: DocumentMetadata;
	created_at: string;
}

export interface DocumentMetadata {
	title?: string;
	parties?: string[];
	date?: string;
	client_name?: string;
	matter_number?: string;
	tags?: string[];
}

export interface Chat {
	id: string;
	user_id: string;
	title: string;
	message_count: number;
	created_at: string;
}

export interface Message {
	id: string;
	chat_id: string;
	role: 'user' | 'assistant' | 'system';
	content: string;
	sources: SourceCitation[];
	created_at: string;
}

export interface SourceCitation {
	document_id: string;
	document_name: string;
	chunk_index: number;
	text_snippet: string;
	relevance_score: number;
}

export interface Routine {
	id: string;
	user_id: string;
	name: string;
	description?: string;
	query: string;
	schedule: string;
	is_active: boolean;
	last_run_at?: string;
	next_run_at?: string;
	run_count: number;
	created_at: string;
}

export interface SavedPrompt {
	id: string;
	user_id: string;
	name: string;
	description?: string;
	category: string;
	template: string;
	variables: string[];
	is_shared: boolean;
	usage_count: number;
	created_at: string;
}

export interface SearchResult {
	document_id: string;
	document_name: string;
	chunk_text: string;
	chunk_index: number;
	score: number;
	metadata: Record<string, any>;
}

export interface LibraryStats {
	total_documents: number;
	by_type: Record<string, number>;
	total_chunks: number;
}

export interface ApiError {
	detail: string;
}

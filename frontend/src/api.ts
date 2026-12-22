export type Document = {
  id: string; title: string; version: string; download_url: string; legal_status: string; verification_status: string
}
export type Provision = {
  id: string; document_id: string; provision_type: string; provision_number: string; heading: string
  page_start: number | null; page_end: number | null
  chapter_number?: string | null; chapter_heading?: string | null; part_number?: string | null
}
export type FullProvision = Provision & { text: string; provenance: { source_url: string; document_title: string; document_version: string; verification_status: string; legal_status: string } }
export type Thread = { id: number; title: string }

export function authHeaders(): Record<string, string> {
  const token = sessionStorage.getItem("lexai-token")
  return token ? { Authorization: "Bearer " + token } : {}
}

export async function request<T>(base: string, path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(base + path, { signal: AbortSignal.timeout(10000), ...init, headers: { ...authHeaders(), ...init?.headers } })
  const data = await response.json()
  if (!response.ok) throw new Error(data.error?.message || 'Request failed')
  return data as T
}

export const button = 'rounded-md border border-stone-300 px-3 py-2 text-sm font-semibold hover:bg-white disabled:opacity-50'
export const input = 'rounded-md border border-stone-400 bg-white p-2 text-sm'

/** One call to an endpoint of app.py. Status 0 means the server was not reached. */
export async function send<T>(
  path: string,
  body?: unknown,
): Promise<{ status: number; data: T | null }> {
  try {
    const res = await fetch(
      `/api/${path}`,
      body === undefined
        ? { cache: 'no-store' }
        : {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body),
          },
    )
    const data = (await res.json().catch(() => null)) as T | null
    return { status: res.status, data }
  } catch {
    return { status: 0, data: null }
  }
}

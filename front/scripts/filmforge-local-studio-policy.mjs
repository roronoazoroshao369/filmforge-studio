// Development-only boundary for a disposable, loopback Studio.
// This is not authentication and must never be used as public ingress.
const hosts = new Set(['127.0.0.1:18889', 'localhost:18889'])
const id = '[A-Za-z0-9_-]{1,64}'
const studio = '/api/v1/studio'
const chapter = studio + '/projects/' + id + '/directing/chapters/' + id
const matches = (pattern, value) => new RegExp('^' + pattern + '$').test(value)
const read = [
  '/health', '/api/v1/film/tasks', '/api/v1/llm/video-generation-options',
  studio + '/projects(?:/style-options|/' + id + ')?',
  studio + '/chapters(?:/' + id + ')?',
  studio + '/entities/(scene|prop|actor|character|costume)',
  studio + '/home/recent-(assets|canvases)', studio + '/experiment-sessions',
  chapter + '(?:/workbench-management|/division/history|/sequences/' + id + '/canvases)?',
]
const create = [studio + '/projects', studio + '/chapters',
  chapter + '/sequences', chapter + '/sequences/' + id + '/canvases']

export function classifyRequest({method, url, headers}) {
  const host = headers.host
  if (!hosts.has(host) || (headers.origin && headers.origin !== 'http://' + host)) return 'deny'
  if (typeof url !== 'string' || !url.startsWith('/')) return 'deny'
  const path = url.split('?')[0]
  // Never authorize a decoded or normalized variant of an API path.
  if (!/^\/[A-Za-z0-9_./-]*$/.test(path) || path.includes('//') ||
      path.split('/').some(part => part === '.' || part === '..')) return 'deny'
  if (method === 'GET' || method === 'HEAD') {
    if (read.some(pattern => matches(pattern, path))) return 'api'
    if (path === '/api' || path.startsWith('/api/') || path === '/health' ||
        path === '/docs' || path === '/redoc' || path === '/openapi.json') return 'deny'
    return 'static'
  }
  if (method === 'POST' && headers.origin === 'http://' + host &&
      /^application\/json(?:\s*;|$)/i.test(headers['content-type'] || '') &&
      create.some(pattern => matches(pattern, path))) return 'api'
  return 'deny'
}

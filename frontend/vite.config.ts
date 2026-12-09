import react from '@vitejs/plugin-react'
import { promisify } from 'node:util'
import { brotliCompress, constants, gzip } from 'node:zlib'
import { defineConfig, type Plugin } from 'vite'

const brotli = promisify(brotliCompress)
const gzipCompress = promisify(gzip)

function precompressedAssets(): Plugin {
  return {
    name: 'precompressed-assets',
    apply: 'build',
    enforce: 'post',
    generateBundle: {
      order: 'post',
      async handler(_options, bundle) {
        await Promise.all(
          Object.entries(bundle).map(async ([fileName, output]) => {
            if (!/\.(?:js|css|html|svg)$/.test(fileName)) return
            const source = output.type === 'chunk' ? output.code : output.source
            const [br, gz] = await Promise.all([
              brotli(source, {
                params: { [constants.BROTLI_PARAM_QUALITY]: 11 },
              }),
              gzipCompress(source, { level: 9 }),
            ])
            this.emitFile({
              type: 'asset',
              fileName: `${fileName}.br`,
              source: br,
            })
            this.emitFile({
              type: 'asset',
              fileName: `${fileName}.gz`,
              source: gz,
            })
          }),
        )
      },
    },
  }
}

const proxy = {
  '/api': { target: process.env.AWARDS_API_TARGET ?? 'http://127.0.0.1:8096' },
}

export default defineConfig({
  plugins: [react(), precompressedAssets()],
  server: { proxy },
  preview: { proxy },
})

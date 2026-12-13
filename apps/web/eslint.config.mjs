import next from 'eslint-config-next/core-web-vitals'
import ts from 'eslint-config-next/typescript'
export default [...next,...ts,{rules:{"@typescript-eslint/no-explicit-any":"error","@next/next/no-img-element":"off"}},{ignores:[".next/**","schema.ts","next-env.d.ts","playwright-report/**","test-results/**"]}]

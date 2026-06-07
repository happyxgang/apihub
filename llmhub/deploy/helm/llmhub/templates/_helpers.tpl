{{- define "llmhub.labels" -}}
app.kubernetes.io/part-of: llmhub
app.kubernetes.io/managed-by: {{ .Release.Service }}
helm.sh/chart: {{ .Chart.Name }}-{{ .Chart.Version }}
{{- end -}}

{{- define "llmhub.databaseUrl" -}}
postgresql+psycopg://{{ .Values.postgres.user }}:{{ .Values.postgres.password }}@postgres:5432/{{ .Values.postgres.db }}
{{- end -}}

{{/* reusable init container: block until Postgres accepts TCP */}}
{{- define "llmhub.waitForPostgres" -}}
- name: wait-for-postgres
  image: busybox:1.36
  command: ["sh","-c","until nc -z postgres 5432; do echo waiting for postgres; sleep 2; done"]
{{- end -}}

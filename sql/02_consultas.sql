-- Consulta 1
SELECT d.doc_id, d.titulo, d.status, COUNT(*) AS total_secoes
FROM horizonte.documentos d
JOIN horizonte.chunks c ON d.doc_id = c.doc_id
GROUP BY d.doc_id, d.titulo, d.status
ORDER BY d.doc_id;

-- Consulta 2
SELECT area_responsavel, COUNT(*) AS total_documentos
FROM horizonte.documentos
WHERE status = 'vigente'
GROUP BY area_responsavel
ORDER BY total_documentos DESC;

-- Consulta 3 sem filtro
SELECT doc_id, secao, texto
FROM horizonte.chunks;

-- Consulta 3 com filtro de partição
SELECT doc_id, secao, texto
FROM horizonte.chunks
WHERE status = 'revogada';

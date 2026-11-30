# VideoEdit Collab

Sala local de revisão colaborativa de vídeos, com reprodução sincronizada, anotações no quadro e comentários vinculados à linha do tempo.

## Executar

Requer Python 3.10 ou superior.

```bash
python collaborative_review.py caminho/para/video.mp4 --port 18766
```

Acesse http://localhost:18766/ e informe seu nome. O servidor escuta na interface local. Os comentários são salvos ao lado do vídeo, em um arquivo com o sufixo `.review_notes.json`.

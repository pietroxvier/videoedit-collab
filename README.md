# VideoEdit Collab

Sala local de revisão colaborativa de vídeos, com reprodução sincronizada, anotações no quadro e comentários vinculados à linha do tempo.

![Sala de revisão no desktop](docs/sala-de-revisao.png)

## Instalação e execução

É necessário ter Git e Python 3.10 ou superior. A aplicação utiliza a biblioteca padrão do Python.

```bash
git clone https://github.com/pietroxvier/videoedit-collab.git
cd videoedit-collab
python collaborative_review.py caminho/para/video.mp4 --port 18766
```

Abra http://localhost:18766/ e informe seu nome. O servidor escuta no endereço local `127.0.0.1`. Os comentários são salvos ao lado do vídeo em um arquivo com o sufixo `.review_notes.json`.

## Instalar com um agente de IA

Em um agente de programação com acesso ao terminal e ao sistema de arquivos, envie a seguinte instrução e substitua o caminho pelo arquivo MP4 desejado.

```text
Clone https://github.com/pietroxvier/videoedit-collab.git, confira se o
Python 3.10 ou superior está disponível e execute a sala de revisão com
o vídeo CAMINHO/DO/VIDEO.mp4 na porta 18766. Confira se
http://localhost:18766/ responde e informe como acessar a sala.
```

O agente precisa ter acesso ao arquivo de vídeo no computador que executará o servidor. Em Windows, use o comando `py` caso `python` não esteja disponível.

## Skills opcionais para agentes

Estas skills de [Emil Kowalski](https://github.com/emilkowalski/skills) orientaram o redesign da interface. Elas são opcionais e não são necessárias para executar a aplicação.

| Skill | Função |
| --- | --- |
| [ask-emil](https://github.com/emilkowalski/skills/tree/main/skills/ask-emil) | Indica uma skill ou sequência adequada para uma tarefa de interface. |
| [emil-design-eng](https://github.com/emilkowalski/skills/tree/main/skills/emil-design-eng) | Orienta o acabamento de componentes, interações, acessibilidade e decisões de movimento. |

Para instalar as duas em um agente compatível, use o instalador do repositório original, que requer Node.js e npm. Selecione as skills e o agente quando solicitado.

```bash
npx skills@latest add emilkowalski/skills
```

Consulte o [repositório original](https://github.com/emilkowalski/skills) para verificar os arquivos, a licença e as opções atuais de instalação.

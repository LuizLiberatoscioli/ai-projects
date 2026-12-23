# Sally

![Sally em pixel art](Sally.png)

Uma gatinha em pixel art que passeia pela área de trabalho do Windows. A Sally conversa em português por texto ou voz, brinca com uma bolinha e pode tirar uma soneca junto à barra de tarefas.

## Primeiros passos

1. Instale o Python 3.11 para Windows com Tkinter.
2. Abra **Abrir Sally.bat**. Clique na gatinha para conversar ou use o botão direito para acessar as preferências.
3. Para o chat, instale o LM Studio e baixe o modelo `qwen/qwen3-4b-2507`. A Sally usa o servidor local em `127.0.0.1:1234`. As animações funcionam mesmo sem o modelo.
4. Para usar voz, abra o PowerShell nesta pasta, execute `python instalar_voz.py` com acesso à internet e reinicie a Sally. O instalador cria um ambiente virtual e baixa os modelos de áudio.

Escolha uma voz no chat e clique em **Ouvir prévia**. O microfone só é ativado em **Falar** ou **Conversa livre**.

Consulte o [guia completo](LEIA-ME.md) para configurar a GPU, os passeios e a privacidade das conversas.

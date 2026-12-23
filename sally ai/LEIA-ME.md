# Sally

Abra **Abrir Sally.bat**. Na primeira vez, a gatinha aparece ao lado da conversa. Nas próximas, clique nela para abrir o chat. Arraste a Sally para escolher o cantinho dela.

- **Clique esquerdo** abre o chat. Enter envia a mensagem.
- **Clique direito ou •••** abre as preferências. Você pode ajustar a frequência das conversas, deixar a Sally em silêncio ou desativar a sobreposição.
- **Carinho, Brincar e Petisco** ativam animações e reações da Sally. Ela só cochila se você pedir. Para acordá-la, clique em Acordar ou envie uma mensagem.
- **Esc ou X** esconde o chat e mantém a Sally na tela. Para encerrar, clique com o botão direito na gatinha e escolha **Sair da Sally**.

## Aparência

A versão em pixel art foi inspirada nas fotos da Sally adulta. Ela tem olhos azul-claros, pelo creme, focinho escuro e um lacinho lilás. O desenho é gerado em `art.py`, sem precisar acessar as fotos originais. A descrição usada no chat fica em `PERSONA`, em `companion.py`.

## Conversa por voz

Abra o chat e aguarde a conexão com o Qwen. A Sally começa em texto, com o microfone desligado.

- **Falar** liga o microfone para uma mensagem. Aguarde o aviso vermelho, fale e faça uma pausa de um segundo. Se ninguém falar em 12 segundos, a Sally volta ao texto.
- **Conversa livre** repete esse processo até você parar. O microfone fecha enquanto a Sally pensa e fala. Cada fala tem limite de cerca de 25 segundos. Conversas de outras pessoas próximas também podem ser transcritas.
- **Parar áudio**, minimizar, esconder o chat ou pedir um cochilo interrompe o áudio. Uma mensagem já enviada ao Qwen ainda pode receber resposta em texto.
- **Miados e ronronados** fica no menu do botão direito. Ative para ouvir efeitos sintetizados nas brincadeiras, nos petiscos e ao fazer carinho fora da conversa por voz.

São usados os dispositivos padrão do Windows. A primeira conversa pode levar alguns segundos para carregar. Se necessário, confira as permissões do microfone para aplicativos de desktop e os dispositivos de entrada e saída nas configurações de som.

O áudio do microfone fica em memória. A transcrição e a resposta entram no mesmo histórico local das mensagens digitadas. A voz usa o processador, independentemente da placa escolhida para o Qwen.

No chat, clique no nome ao lado de **Voz** ou abra **••• → Voz da Sally**. Escolha **Sally alegre** (padrão), **Sally suave**, **Dora** ou **Helena original**. A escolha fica salva. **Ouvir prévia** toca uma frase de exemplo sem abrir o microfone nem enviar mensagens. Trocar de voz encerra a conversa por áudio em andamento.

As duas variações da Sally combinam a voz Dora com outros timbres do Kokoro e ajustam o ritmo. A Helena usa o Piper.

Os modelos [Kokoro](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0), [Whisper Small](https://huggingface.co/Systran/faster-whisper-small) e [Helena](https://huggingface.co/brunodbarros/piper-tts-pt_BR-helena-medium) ficam em `audio-models`. Para reinstalar em outro computador, execute `python instalar_voz.py` com Python 3.11 e internet. Depois, a voz funciona offline. Para testar sem gravar nem tocar som, execute `.venv\Scripts\python.exe test_voice.py --live`.

## Companhia e passeios

Ao fechar o chat, a Sally passeia sozinha pela área útil do monitor principal. Ela caminha nos dois sentidos, faz pequenas pausas e prefere a parte de baixo da tela. Quando quiser conversar, aproxime o mouse e clique nela. A Sally para quando o ponteiro está sobre ela, durante o chat, enquanto você a arrasta e no cochilo.

Para deixá-la em um cantinho, desmarque **Passear pela área de trabalho** no menu de contexto e arraste-a para onde quiser. Também dá para ativar ou desativar os passeios na janela do chat. Ela lembra da escolha. Carinho, petiscos e brincadeiras são opcionais e não há medidores de necessidades.

Por padrão a Sally só conversa quando você chama. Caso queira receber mensagens espontâneas entre 8h e 22h, use **Puxar assunto** e selecione o intervalo de silêncio desejado entre 15 e 120 minutos. Para voltar ao modo silencioso, escolha **Só quando eu chamar**.

## IA local

O modo texto usa Python 3.11 com Tkinter e bibliotecas padrão. A conversa usa o Qwen3 4B Instruct 2507 em **127.0.0.1:1234**, no LM Studio. Ao abrir, a Sally tenta iniciar o servidor local e carregar o modelo instalado se necessário. As animações continuam funcionando sem IA.

Clique com o botão direito na Sally e abra **Placa de vídeo**. A escolha fica salva.

- **Automático (LM Studio)** é o padrão. O LM Studio decide como executar o modelo. Ao conectar, a Sally mostra a placa detectada quando consegue identificá-la.
- **Uma placa NVIDIA específica** restringe a conversa à placa escolhida. A Sally verifica pelo NVIDIA SMI se o processo do Qwen usa apenas essa GPU antes de enviar cada mensagem. Se a verificação falhar, a conversa pausa. Selecione a placa no LM Studio, recarregue o Qwen e clique em **Reconectar ao LM Studio**. A Sally não move um modelo já carregado entre placas.
- Se trocar de placa e a anterior ficar indisponível, escolha **Automático** ou selecione a nova placa.

Fechar a Sally não encerra o servidor do LM Studio nem descarrega o modelo. Para liberar a memória da placa, descarregue o modelo no LM Studio.

## Conversas e privacidade

O banco SQLite fica em `%LOCALAPPDATA%\SallyPet\sally.sqlite3`, separado do projeto. Ele guarda preferências, posição e até 200 mensagens em texto local. A janela reabre com até 40 mensagens. A IA recebe até 16 mensagens recentes, com limite de tamanho, além do horário e das interações. A Sally só abre o microfone durante a escuta ativada por você. Ela não captura a tela nem a câmera. A opção **Limpar conversa** apaga as mensagens do banco da Sally. Eventuais registros do LM Studio são independentes.

## Arquivos

- `sally.pyw` contém a interface e a rotina.
- `art.py` desenha os sprites em pixel art.
- `companion.py` contém a personalidade, o armazenamento e a integração com o modelo.
- `python test_sally.py --live` testa a interface e a IA usando um banco temporário.


## Aventuras

Clique com o botão direito na Sally e abra **Aventuras** para jogar bolinha, perseguir uma borboleta, subir numa janela ou deitar junto à barra de tarefas. Afaste o mouse da gatinha para ela começar. Se o chat estiver aberto, ele fica escondido durante a brincadeira.

Com os passeios ligados, ela também escolhe essas atividades sozinha. Para o salto, deixe uma janela visível no monitor principal com pelo menos 186 pixels livres acima dela. Se a janela se mover ou fechar, a Sally desce. Ela usa a posição e o tamanho das janelas, sem capturar a tela. O descanso acontece na borda inferior da área útil, acima da barra quando ela fica embaixo. A Sally volta a passear sozinha depois de descansar.

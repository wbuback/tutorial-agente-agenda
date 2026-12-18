# IA na Vida Real | Um agente para a sua agenda

Você pode baixar, modificar e incrementar este projeto para adaptá-lo à sua rotina. O exemplo consulta a agenda de amanhã, sugere uma vaga, aguarda confirmação e gera um arquivo de calendário.

Este laboratório roda no seu computador. Você precisa do Python 3.10 ou superior com SQLite e de um navegador. O vídeo usa Python 3.12. Não há bibliotecas externas, cadastro, API ou cobrança por uso. Utilize dados fictícios.

## Reproduza o episódio

1. No GitHub, escolha **Code → Download ZIP**. Extraia o ZIP inteiro e abra a pasta extraída no VS Code. Use **Terminal → Novo Terminal** na pasta em que estão agenda.py e index.html.
2. No Windows execute `py agenda.py`. No macOS ou Linux execute `python3 agenda.py`. Se o comando no seu computador for `python`, use `python agenda.py`. Mantenha o terminal aberto. Caso o navegador não abra, copie o endereço local que aparece no terminal.
3. Digite **O que eu tenho às 15h?** e clique em **Enviar pedido**. Confira o resultado **15h · Consulta**.
4. Substitua o texto por **Marca uma reunião às 15h** e envie. Confira que as 16h continuam livres até você clicar em **Confirmar 16h**.
5. Atualize a página. A reunião deve permanecer às 16h. Se baixar o arquivo ICS, abra-o no seu calendário e confira a data e o fuso antes de importar. O arquivo usa hora local e não convida participantes. A importação é manual, sem sincronização posterior.
6. Encerre com Ctrl+C no terminal. Para repetir o exercício do zero, extraia o ZIP em outra pasta. A agenda do primeiro teste permanece intacta.

O aplicativo sempre exibe o dia seguinte à data local da inicialização. Se mudar de dia, encerre e reabra o programa. Ele guarda as datas anteriores em agenda.sqlite, criado na primeira execução. Só são aceitos horários inteiros de 14h a 18h. Os compromissos duram uma hora e os novos eventos têm o título fixo Reunião.

## Do código à tela

Na gravação, o VS Code para a Web usa uma extensão local para executar o Python. Para obter o mesmo resultado no VS Code instalado, abra o terminal na pasta do projeto e rode `python3 consulta.py` ou `py consulta.py` no Windows.

O arquivo consulta.py contém o primeiro exemplo. Rode-o e substitua 15 por 16 ou 17 na linha de hora. O método get devolve o compromisso se a chave existir, ou Livre se ela estiver ausente.

Abra agenda.py para acompanhar a segunda parte.

- EXEMPLOS fornece as frases de treino. Na inicialização, contagens e vocabulario alimentam um classificador Naive Bayes multinomial. intencao compara as evidências de consultar e agendar. O exemplo é pequeno e pode interpretar uma frase de forma incorreta. Datas, negações e pedidos complexos não são compreendidos de forma geral. Não é um modelo de linguagem generativo.
- horario extrai um único número. sugerir procura o primeiro horário livre a partir do solicitado. Agenda.pedir usa essas funções sem escrever um evento. Uma proposta é mantida em memória até a confirmação, o descarte ou o encerramento.
- Agenda.confirmar consome a proposta. SQLite impõe uma chave única por data e hora para impedir dois eventos na mesma vaga. Agenda.exportar gera o arquivo de calendário.
- index.html envia os pedidos ao servidor Python local e exibe a resposta. O exemplo é individual, sem autenticação, com dados em texto claro. Não publique o servidor na internet.

## Personalize no config.py

Imagine uma loja que atende até as 21h e recebe pedidos de encaixe. Para oferecer a última reunião das 20h às 21h, troque `ULTIMA_HORA = 18` por `ULTIMA_HORA = 20`. Em `FRASES_AGENDAR`, adicione uma linha antes do colchete final.

```python
FRASES_AGENDAR = [
    "marca uma reunião",
    "quero agendar",
    "encaixa pra mim",
]
```

Salve o arquivo, encerre o servidor com Ctrl+C e rode o mesmo comando de inicialização. No novo endereço, envie **Encaixa pra mim às 20h**. Confira a proposta e confirme. A consulta **Estou livre às 20h?** deve retornar a reunião. Para ensinar novas formas de consultar, edite FRASES_CONSULTAR. Use exemplos sem dados de clientes.

O intervalo configurado precisa conter 15h e 17h, usadas pelos dois compromissos de demonstração. Para um cenário com vários profissionais, durações variáveis ou horários fracionados, será preciso adaptar o banco, a validação, a busca de horários e a tela.

## Experimente

Rode `python3 testes.py -v` ou `py testes.py -v` para validar o fluxo sem alterar sua agenda. Depois, com as 16h ocupadas, peça outra reunião às 15h. O agente deve pular o treino das 17h e sugerir 18h. Para experimentar o treinamento, acrescente frases em config.py e reinicie o programa.

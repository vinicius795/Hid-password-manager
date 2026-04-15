# Arduino Uno como teclado HID com varios botoes

Este projeto usa as duas MCUs do `Arduino Uno R3`:

- `ATmega16U2`: aparece no PC como teclado USB e digita a string recebida.
- `ATmega328P`: le os botoes e envia ao `16U2` qual string deve ser digitada.

## Arquivos

- `UnoKeyboardBridge16U2/UnoKeyboardBridge16U2.ino`: sketch do `16U2`.
- `UnoButtonSender328P/UnoButtonSender328P.ino`: sketch do `ATmega328P`.
- `ProMicroOledMenuHID32U4/ProMicroOledMenuHID32U4.ino`: menu em display OLED `I2C` com selecao de strings e envio via `HID` em placas `ATmega32U4`.
- `ProMicroOledMenuHID32U4/AppConfig.h`: pinos, tempos e configuracoes gerais do app.
- `ProMicroOledMenuHID32U4/FeatureConfig.h`: flags de compilacao das features e idioma da interface.
- `ProMicroOledMenuHID32U4/DisplayHelpers.h` e `ProMicroOledMenuHID32U4/DisplayHelpers.cpp`: helpers compartilhados de UI do OLED.
- `ProMicroOledMenuHID32U4/EepromConfig.h`: layout temporario do banco na EEPROM.
- `ProMicroOledMenuHID32U4/Localization.h`: textos da interface por idioma.
- `ProMicroOledMenuHID32U4/MenuNavigation.h` e `ProMicroOledMenuHID32U4/MenuNavigation.cpp`: navegacao compartilhada para listas.
- `ProMicroOledMenuHID32U4/Storage.h` e `ProMicroOledMenuHID32U4/Storage.cpp`: carga inicial, leitura e gravacao da EEPROM.
- `ProMicroOledMenuHID32U4/RecentMode.h` e `ProMicroOledMenuHID32U4/RecentMode.cpp`: modo `Recentes`.
- `ProMicroOledMenuHID32U4/ListMode.h` e `ProMicroOledMenuHID32U4/ListMode.cpp`: modo `Lista`.
- `ProMicroOledMenuHID32U4/JumpLetterMode.h` e `ProMicroOledMenuHID32U4/JumpLetterMode.cpp`: modo `Ir para letra`, compilado so se habilitado.
- `ProMicroOledMenuHID32U4/SearchMode.h` e `ProMicroOledMenuHID32U4/SearchMode.cpp`: modo `Buscar`, compilado so se habilitado.
- `ProMicroOledMenuHID32U4/UsbApi.h` e `ProMicroOledMenuHID32U4/UsbApi.cpp`: API serial USB para criar, editar e deletar credenciais.

## Novo modo para Pro Micro / 32U4

O sketch `ProMicroOledMenuHID32U4.ino` foi pensado para placas `ATmega32U4` com USB nativo, como `Pro Micro` e similares.

Funciona assim:

- abre um menu inicial com `Recentes` e `Lista`
- navega para cima e para baixo com dois botoes
- abre a opcao atual com `#`
- volta ao menu anterior com `*`
- carrega os itens salvos na `EEPROM` interna do `ATmega32U4`

### Bibliotecas

Instale no Arduino IDE:

- `Adafruit GFX Library`
- `Adafruit SSD1306`

### Display esperado

O codigo assume um display OLED `128x64` via `I2C`.
O sketch tenta `0x3C` e depois `0x3D` automaticamente.

### Feature flags

O arquivo central para controlar o que entra ou nao na compilacao e `ProMicroOledMenuHID32U4/FeatureConfig.h`.

Exemplo atual:

```cpp
#define APP_LANGUAGE APP_LANGUAGE_PT_BR

#define FEATURE_MENU_RECENT 0
#define FEATURE_MENU_LIST 1
#define FEATURE_MENU_JUMP_LETTER 0
#define FEATURE_MENU_SEARCH 0
#define FEATURE_USB_API 1

#define FEATURE_SECURE_BOOT 0
#define FEATURE_UNLOCK_PASSWORD 0
#define FEATURE_SELF_DESTRUCTION 0
#define FEATURE_EDIT_ENTRY 0
#define FEATURE_GENERATE_RANDOM_PASSWORD 0
```

Idiomas disponiveis hoje:

- `APP_LANGUAGE_PT_BR`
- `APP_LANGUAGE_EN`
- `APP_LANGUAGE_ES`

Toda feature nova deve seguir esse mesmo padrao: uma flag em `FeatureConfig.h` e condicionais `#if` nos arquivos afetados.

### EEPROM

O sketch agora usa a `EEPROM` interna do `32U4` para armazenar os itens do menu.
Na primeira inicializacao, se a `EEPROM` estiver vazia ou invalida, ele grava uma carga inicial padrao.

O arquivo principal para ajustar a estrutura do banco atual e `ProMicroOledMenuHID32U4/EepromConfig.h`.
O banco atual usa uma chave `id` interna e a tabela de credenciais tem: `id`, `nome`, `usuario` e `senha`.
Na mesma EEPROM tambem existe uma area separada para `Recentes`, persistindo os `10` itens usados mais recentemente.

Limites atuais:

- ate `8` itens
- `id` numerico interno por credencial
- nome com ate `15` caracteres
- usuario com ate `23` caracteres
- senha com ate `48` caracteres
- historico persistente de ate `10` IDs em `Recentes`

### Carga inicial da EEPROM

Edite este bloco em `ProMicroOledMenuHID32U4/ProMicroOledMenuHID32U4.ino` se quiser mudar os dados gravados na primeira inicializacao:

```cpp
const Storage::SeedCredential kDefaultCredentials[] = {
    {"Email UniBrasil", "viniciusmoraes@unibrasil.com.br", "SenhaEmail123"},
    {"Portal Academico", "acad\\dev", "UniBrasil%55744\r"},
    {"Conta Teste", "usuario.teste", "Senha123\r"},
    {"Demo", "teste.demo", "MinhaSenha!\r"},
};
```

Cada item tem:

- o `id`, usado como chave interna
- o `nome`, que aparece na lista principal
- o `usuario`, que pode ser transmitido na tela de detalhe
- a `senha`, que pode ser transmitida na tela de detalhe

Depois que a `EEPROM` estiver inicializada, alterar esse bloco no codigo nao muda mais os dados ja gravados na placa.
Essa lista so e usada como carga padrao quando a `EEPROM` ainda nao foi preparada.

Atalhos suportados dentro da string:

- `\n`: Enter
- `\r`: Enter
- `\t`: Tab
- `\b`: Backspace

### Pinos dos botoes

Os pinos dos botoes foram deixados no topo do sketch para facilitar ajuste:

```cpp
constexpr uint8_t BTN_UP_PIN = 2;
constexpr uint8_t BTN_DOWN_PIN = 3;
constexpr uint8_t BTN_AUX_PIN = 4;
constexpr uint8_t BTN_SEND_PIN = 5;
```

Se a ordem `K1..K4` do seu modulo nao bater com os simbolos do silk (`^`, `v`, `#`, `*`), basta trocar esses numeros.

### Proximo passo

Neste ponto, os dados ja estao persistentes na `EEPROM` e a navegacao ficou assim:

- `Lista`: mostra todos os itens em ordem alfabetica por `nome`
- `Detalhe`: ao abrir uma credencial, permite escolher entre transmitir `usuario` ou `senha`

No build padrao atual:

- `Lista` esta habilitada
- `Recentes` esta desabilitada
- `Ir para letra` esta desabilitada
- `Buscar` esta desabilitada
- `USB API` esta habilitada

### API serial USB

O sketch agora aceita comandos simples por `Serial USB`, um por linha, no formato:

```text
C|Nome|Usuario|Senha
E|ID|Nome|Usuario|Senha
D|ID
```

Regras atuais:

- `C` cria uma nova credencial e o `Arduino` gera o `id`
- `E` edita uma credencial existente pelo `id`
- `D` deleta uma credencial existente pelo `id`
- no comando `E`, campo vazio significa `nao alterar`
- cada comando deve terminar com `\n`

Respostas da placa:

```text
OK|C|12
OK|E|12
OK|D|12
ERR|C
ERR|E
ERR|D
```

Escapes suportados nos campos:

- `\\n`
- `\\r`
- `\\t`
- `\\b`
- `\\\\`
- `\\|`

Exemplos:

```text
C|Portal|meu.usuario|MinhaSenha123
E|3||novo.usuario|
E|3|||SenhaNova\\t123\\r
D|3
```

Para reduzir o tamanho do firmware, `Ir para letra` e `Buscar` foram removidos temporariamente do build.
O proximo passo natural e recoloca-los quando o fluxo principal estiver estabilizado ou quando houver margem suficiente de flash.

## Como personalizar a mensagem

Edite estas linhas em `UnoKeyboardBridge16U2/UnoKeyboardBridge16U2.ino`:

```cpp
const char MESSAGE_1[] PROGMEM = "String D1\r";
const char MESSAGE_2[] PROGMEM = "String D2\r";
...
const char MESSAGE_13[] PROGMEM = "String D13\r";
```

Atalhos suportados dentro da string:

- `\n`: Enter
- `\r`: Enter
- `\t`: Tab
- `\b`: Backspace

Limite atual: `48` bytes.

## Ligacao dos botoes

- `COM` de cada botao no `GND`
- botoes nos pinos `D2` ate `D13`

O sketch usa `INPUT_PULLUP`, entao cada pino fica em `HIGH` solto e vai para `LOW` quando o botao correspondente for pressionado.

## Mapeamento

- `D2` envia `MESSAGE_2`
- `D3` envia `MESSAGE_3`
- `D4` envia `MESSAGE_4`
- `D5` envia `MESSAGE_5`
- `D6` envia `MESSAGE_6`
- `D7` envia `MESSAGE_7`
- `D8` envia `MESSAGE_8`
- `D9` envia `MESSAGE_9`
- `D10` envia `MESSAGE_10`
- `D11` envia `MESSAGE_11`
- `D12` envia `MESSAGE_12`
- `D13` envia `MESSAGE_13`

## Ordem de upload

Antes de tudo, o `Uno` precisa ja estar com `HoodLoader2` instalado no `16U2`.

1. Grave `UnoKeyboardBridge16U2.ino`
2. Grave `UnoButtonSender328P.ino`

### Upload do 16U2

No Arduino IDE:

- instale o pacote `HoodLoader2`
- selecione a placa `HoodLoader2 16u2`
- na opcao de board/variant, escolha `HoodLoader2 Uno`
- envie `UnoKeyboardBridge16U2.ino`

### Upload do 328P

No Arduino IDE:

- selecione a placa `HoodLoader2 Uno`
- envie `UnoButtonSender328P.ino`

## Observacoes

- `D1` nao pode ser usado como botao neste arranjo, porque ele e o `TX` da serial usada para o link entre `ATmega328P` e `ATmega16U2`.
- O texto digitado depende do layout de teclado do sistema operacional. Em layout `PT-BR/ABNT2`, alguns simbolos podem sair diferentes do layout `US`.
- O sketch do `16U2` usa `KeyboardLayout_pt_PT` com tratamento manual para `\`, pois e o layout pronto mais proximo do `ABNT2`.
- Prefira texto ASCII simples. Caracteres acentuados dependem muito do layout ativo no Windows e podem nao sair como esperado.

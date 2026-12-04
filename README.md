<div align="center">

# Inventário Regional

Aplicativo desktop para Windows desenvolvido com **Python**, **PySide6** e **SQLite** para gestão de equipamentos e movimentações.

</div>

---

## Funcionalidades

<ul>
  <li>Cadastro de equipamentos com número de inventário, tipo, secretaria responsável, setor, login do responsável e observações.</li>
  <li>Campos específicos conforme o tipo de equipamento:
    <ul>
      <li><strong>Monitor:</strong> tamanho da tela.</li>
      <li><strong>Computador:</strong> sistema operacional (Windows ou Linux).</li>
      <li><strong>Impressora:</strong> tipo de conexão (Local ou Rede), exibindo o campo de IP quando for de rede.</li>
    </ul>
  </li>
  <li>Tipos iniciais de equipamento (<strong>Computador</strong>, <strong>Notebook</strong>, <strong>Monitor</strong>, <strong>Impressora</strong>, <strong>Nobreak</strong>, <strong>Projetor</strong> e <strong>Periférico</strong>), com possibilidade de adicionar novos tipos na hora do cadastro ou edição.</li>
  <li>Consulta na aba <strong>Banco de dados</strong> com pesquisa por texto e filtros de seleção por <strong>tipo</strong> e <strong>setor</strong>.</li>
  <li>Edição e exclusão de equipamentos (ao excluir um equipamento, movimentações em aberto vinculadas a ele são removidas, enquanto o histórico concluído é preservado).</li>
  <li>Exportação da listagem exibida para Excel (<code>.xlsx</code>).</li>
  <li>Controle de movimentações em aberto (criar, editar observação, concluir ou excluir) e histórico permanente das movimentações concluídas.</li>
</ul>

## Estrutura do projeto

<ul>
  <li><code>main.py</code>: código completo da aplicação (interface, regras de negócio e estrutura do banco SQLite).</li>
  <li><code>requirements.txt</code>: dependências Python (<code>PySide6</code> e <code>openpyxl</code>).</li>
  <li><code>README.md</code>: documentação do projeto.</li>
  <li><code>inventario.db</code>: banco de dados local SQLite criado (e atualizado automaticamente) na pasta de execução.</li>
</ul>

## Requisitos

<ul>
  <li>Windows 10 ou 11</li>
  <li>Python 3.10 ou superior</li>
</ul>

## Executar pelo VS Code

<ol>
  <li>Baixe ou extraia a pasta do projeto.</li>
  <li>Abra a pasta <code>inventario_regional</code> no VS Code.</li>
  <li>Abra o terminal integrado.</li>
  <li>
    <p>Crie um ambiente virtual:</p>
    <pre lang="powershell">py -m venv .venv</pre>
  </li>
  <li>
    <p>Ative o ambiente:</p>
    <pre lang="powershell">.\.venv\Scripts\Activate.ps1</pre>
    <details>
      <summary>Se o PowerShell bloquear a ativação (clique para ver o comando no CMD)</summary>
      <pre lang="cmd">.venv\Scripts\activate.bat</pre>
    </details>
  </li>
  <li>
    <p>Instale as dependências:</p>
    <pre lang="powershell">python -m pip install --upgrade pip
pip install -r requirements.txt</pre>
  </li>
  <li>
    <p>Execute:</p>
    <pre lang="powershell">python main.py</pre>
  </li>
  <p>Verificar se está selecionada a pasta certa, qlqr coisa muda com cd .\inventario_regional</p>
</ol>

<p>O arquivo <code>inventario.db</code> será criado (ou atualizado) automaticamente na pasta do projeto na primeira execução.</p>

## Gerar executável Windows (<code>.exe</code>)

<p>Com o ambiente virtual (<code>.venv</code>) ativado e as dependências instaladas, execute:</p>

<pre lang="powershell">pip install pyinstaller
pyinstaller --clean --noconfirm --windowed --name InventarioRegional main.py</pre>

<p>O executável ficará em <code>dist\InventarioRegional\InventarioRegional.exe</code>. Para usar em outro PC sem Python, envie a pasta <code>dist\InventarioRegional</code> compactada em <code>.zip</code>.</p>

---

<div align="center">
  <p><strong>Controle de Inventário com Python</strong></p>
  <p>Desenvolvido por <strong>Rafael Kazuhito</strong></p>
</div>

<h1># Inventário Regional</h1>

<p> Aplicativo desktop para Windows desenvolvido com Python, PySide6 e SQLite para gestão de equipamentos e movimentações.</p>

<br>
<h2>## Funcionalidades </h2>
<p> 
  <ul>
<li> Cadastro de equipamentos com número de inventário, tipo, secretaria responsável, setor, login do responsável e observações.</li>
<li> Campos específicos conforme o tipo de equipamento:<br>
  - **Monitor:** tamanho da tela.<br>
  - **Computador:** sistema operacional (Windows ou Linux).<br>
  - **Impressora:** tipo de conexão (Local ou Rede), exibindo o campo de IP quando for de rede.</li>
<li> Tipos iniciais de equipamento (**Computador**, **Notebook**, **Monitor**, **Impressora**, **Nobreak**, **Projetor** e **Periférico**), com possibilidade de adicionar novos tipos na hora do cadastro ou edição.</li>
<li> Consulta na aba **Banco de dados** com pesquisa por texto e filtros de seleção por **tipo** e **setor**.</li>
<li> Edição e exclusão de equipamentos (ao excluir um equipamento, movimentações em aberto vinculadas a ele são removidas, enquanto o histórico concluído é preservado).</li>
<li> Exportação da listagem exibida para Excel (`.xlsx`).</li>
<li> Controle de movimentações em aberto (criar, editar observação, concluir ou excluir) e histórico permanente das movimentações concluídas.</li>
  </ul>
</p>
<h2> ## Estrutura do projeto </h2>
<ul>
<li> `main.py`: código completo da aplicação (interface, regras de negócio e estrutura do banco SQLite).</li>
<li> `requirements.txt`: dependências Python (`PySide6` e `openpyxl`).</li>
<li> `README.md`: documentação do projeto.</li>
<li> `inventario.db`: banco de dados local SQLite criado (e atualizado automaticamente) na pasta de execução.</li>
</ul><br>
<h2>## Requisitos </h2>
<p>- Windows 10 ou 11</p>
<p>- Python 3.10 ou superior</p>
<br>
<h2> ## Executar pelo VS Code </h2>
<ol>
<li> Baixe ou extraia a pasta do projeto.</li>
<li> Abra a pasta `inventario_regional` no VS Code.</li>
<li> Abra o terminal integrado.</li>
<li> Crie um ambiente virtual:
<br>
   ```powershell<br>
   py -m venv .venv<br>
   ```<br>
</li>
<li>
 Ative o ambiente:

   ```powershell<br>
   .\.venv\Scripts\Activate.ps1<br>
   ```<br>
<br>
   Se o PowerShell bloquear a ativação, use o terminal CMD e execute:<br>
<br>
   ```cmd<br>
   .venv\Scripts\activate.bat<br>
   ```<br>
</li>
<li>
Instale as dependências:
<br>
   ```powershell<br>
   python -m pip install --upgrade pip<br>
   pip install -r requirements.txt<br>
   ```<br>
</li>
<li>
Execute:<br>

   ```powershell<br>
   python main.py<br>
   ```<br>
</li>
</ol>
<br>
<p>O arquivo `inventario.db` será criado (ou atualizado) automaticamente na pasta do projeto na primeira execução.</p>

<h2> ## Gerar executável Windows (`.exe`)</h2>
<p>Com o ambiente virtual (`.venv`) ativado e as dependências instaladas, execute:
<br><br>
```powershell <br>
pip install pyinstaller<br>
pyinstaller --clean --noconfirm --windowed --name InventarioRegional main.py<br>
```<br>
<br>
O executável ficará em `dist\InventarioRegional\InventarioRegional.exe`. Para usar em outro PC sem Python, envie a pasta `dist\InventarioRegional` compactada em `.zip`.#� <br>

</p>
�C�o�n�t�r�o�l�e�-�d�e�-�I�n�v�e�n�t�á�r�i�o�-�c�o�m�-�P�y�t�h�o�n�<br><br><br>
Desenvolvido por Rafael Kazuhito�
�

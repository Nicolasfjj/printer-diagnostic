document.addEventListener("DOMContentLoaded", () => {

    const campoBusca = document.getElementById("historicoBusca");
    const tabela = document.getElementById("tabelaHistorico");
    const resultado = document.getElementById("historicoResultado");

    // Interrompe a execução se os elementos não existirem.
    if (!campoBusca || !tabela || !resultado) {
        return;
    }

    const linhas = Array.from(tabela.querySelectorAll("tbody tr"));

    // Remove acentos e ignora diferenças entre maiúsculas e minúsculas.
    function normalizarTexto(texto) {
        return texto
            .normalize("NFD")
            .replace(/[\u0300-\u036f]/g, "")
            .toLowerCase()
            .trim();
    }

    function pesquisarDiagnosticos() {

        const termo = normalizarTexto(campoBusca.value);

        let encontrados = 0;

        linhas.forEach((linha) => {

            // Ignora a última coluna, que contém os controles de ações.
            const textoLinha = Array.from(linha.cells)
                .slice(0, -1)
                .map(celula => celula.textContent)
                .join(" ");

            const corresponde = normalizarTexto(textoLinha)
                .includes(termo);

            linha.hidden = !corresponde;

            if (corresponde) {
                encontrados++;
            }

        });

        // Atualiza a quantidade de registros encontrados.
        resultado.textContent =
            encontrados === 0
                ? "Nenhum diagnóstico encontrado."
                : `Exibindo ${encontrados} de ${linhas.length} diagnósticos.`;
    }

    // Pesquisa automaticamente enquanto o usuário digita.
    campoBusca.addEventListener("input", pesquisarDiagnosticos);

    // Exibe a quantidade inicial de registros.
    pesquisarDiagnosticos();

});

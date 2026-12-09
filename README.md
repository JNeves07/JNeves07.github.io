# Portfólio  -  João Marcelo

Portfólio estático de **João Marcelo Neves de Lima**, engenheiro de software e desenvolvedor full-stack. O site publicado no GitHub Pages é gerado a partir de dados em JSON e de um template HTML, usando apenas a biblioteca padrão do Python.

O currículo [`curriculo-joao-marcelo.pdf`](curriculo-joao-marcelo.pdf) faz parte do site e é mantido sem alterações pelo gerador.

O kit de perfil [`linkedin-kit.pdf`](linkedin-kit.pdf) reúne headline, seção Sobre, experiência, formação, certificados, projetos, competências, destaques, checklist e modelos de mensagens prontos para copiar no LinkedIn. A versão em texto está em [`linkedin-kit.txt`](linkedin-kit.txt) e o banner em [`linkedin-banner.png`](linkedin-banner.png).

## Tecnologias

- **Python 3.15** (compatível com 3.13)  -  leitura de JSON, validação, escape e renderização com `string.Template`.
- **HTML5, CSS3 e JavaScript**  -  layout responsivo, sem frameworks de front-end. O JavaScript é opcional e cuida de revelações no scroll, contadores, scrollspy, checklist animado da triagem, filtros e paginação dos projetos e do jogo Rota de Deploy.
- **GitHub Pages**  -  publicação do `index.html` na raiz do repositório.
- **Docker**  -  build reproduce o ambiente Python 3.15 em qualquer máquina.
- **GitHub Actions**  -  testes, checagem do HTML versionado e upload do site como artifact.
- **`unittest`**  -  testes embutidos na biblioteca padrão, sem `pip install`.

Stack apresentada no portfólio: **PHP/Laravel, Python/FastAPI, C#/ASP.NET Core, React, Docker, APIs REST, PostgreSQL, MySQL e testes automatizados**.

## Pré-requisitos

- Python 3.13 ou 3.15 (testado nas duas versões na CI).
- Opcional: Docker para gerar o site sem instalar Python localmente.
- Não há dependências externas: nada de `requirements.txt` nem `pip install`.

## Estrutura

```text
.
├── .github/
│   └── workflows/
│       └── ci.yml                 # Testes, build e artifact
├── site/
│   ├── data.json                  # Conteúdo do portfólio (textos, links, projetos)
│   └── template.html              # Layout com placeholders $nome
├── tests/
│   └── test_build.py              # Testes unittest do gerador
├── build.py                       # CLI que gera index.html na raiz
├── index.html                     # Site versionado, servido pelo GitHub Pages
├── joao-marcelo.jpg               # Foto usada no hero, na triagem e no JSON-LD
├── og-image.png                   # Imagem de compartilhamento (1200 × 630 px)
├── robots.txt                     # Indexação e referência ao sitemap
├── sitemap.xml                    # URLs publicadas no GitHub Pages
├── curriculo-joao-marcelo.pdf     # Currículo (preservado)
├── linkedin-kit.pdf               # Kit de perfil para copiar no LinkedIn
├── linkedin-kit.txt               # Mesmo conteúdo em texto puro
├── linkedin-banner.png            # Banner 1584 × 396 px
├── Dockerfile                     # Build em Python 3.15-slim
└── README.md
```

## Como funciona

```text
site/data.json ──► build.py ──► index.html ──► GitHub Pages
site/template.html     │
                       └── string.Template + html.escape
```

`build.py` valida os dados (campos obrigatórios, URLs http(s)/mailto, PDF relativo), escapa todos os valores dinâmicos e preenche o template. Se algum campo estiver ausente ou inseguro, o comando termina com uma mensagem clara e não sobrescreve o HTML.

## Build

Na raiz do repositório:

```bash
python build.py
```

Saída esperada:

```text
Site gerado: .../index.html
```

Opções úteis:

```bash
# Confere se o index.html versionado está atualizado, sem alterá-lo
python build.py --check

# Usa arquivos alternativos (útil em scripts ou testes)
python build.py --data site/data.json --template site/template.html --output index.html
```

Com Docker:

```bash
docker build -t portifolio-jneves07 .
docker run --rm -v "$PWD:/app" portifolio-jneves07
```

O volume montado faz o `index.html` gerado aparecer na pasta atual.

## Preview local

Depois do build, sirva a pasta na porta 8000:

```bash
python -m http.server 8000
```

Acesse <http://localhost:8000>. O nome da pasta não importa: o servidor serve `index.html` e o PDF a partir da raiz.

## SEO e acessibilidade

O template inclui título e descrição únicos, `canonical`, Open Graph, Twitter Card, `theme-color`, favicon em SVG e JSON-LD do tipo `Person`. A raiz do repositório publica `robots.txt`, `sitemap.xml` e a imagem `og-image.png` usada no compartilhamento.

A página usa HTML semântico, link para pular ao conteúdo, foco visível, contraste adequado e respeito a `prefers-reduced-motion`. Toda a navegação funciona sem JavaScript; as animações são progressivas e desligadas automaticamente para quem prefere menos movimento.

## Kit LinkedIn

O kit reúne os textos do perfil profissional em um PDF A4 de oito páginas, com blocos prontos para copiar e links clicáveis:

- [`linkedin-kit.pdf`](linkedin-kit.pdf)  -  versão diagramada, com capa e checklist.
- [`linkedin-kit.txt`](linkedin-kit.txt)  -  mesmo conteúdo em texto puro, para colar sem quebras de linha.
- [`linkedin-banner.png`](linkedin-banner.png)  -  banner de 1584 × 396 px.

Todo o conteúdo parte do currículo e dos repositórios públicos. Datas, vínculos e resultados não foram inventados.

## Testes

```bash
python -m unittest discover -s tests -v
```

A suíte verifica que o HTML gerado contém nome, seções, projetos, categorias, jogo, tecnologias, link do currículo e links dos repositórios, que o `index.html` versionado está idempotente, que dados inválidos e JSON corrompido geram erros amigáveis, que placeholders ausentes são reportados e que `robots.txt`, `sitemap.xml` e `og-image.png` estão presentes.

## CI

`.github/workflows/ci.yml` executa em *push* na branch `main`, em *pull requests* e manualmente:

1. testes com `python -m unittest discover -s tests -v`;
2. `python build.py --check` para garantir que o HTML commitado corresponde aos dados;
3. `python build.py` para gerar o site;
4. upload de `index.html` como artifact `portfolio-index`.

A matriz roda no Python 3.13 e 3.15. Não há segredos no repositório.

## Personalização

Edite apenas `site/data.json` para alterar textos, projetos, tecnologias e links. Depois rode `python build.py` e commite o `index.html` resultante. Para mudar o visual, edite `site/template.html` mantendo os placeholders `$...` utilizados em `build.py`.

# FestDrinks na Locaweb: deploy pelo GitHub Actions

O GitHub hospeda o código; o GitHub Actions transfere os arquivos públicos para a hospedagem. A Locaweb documenta [deploy via GitHub Actions e FTP](https://www.locaweb.com.br/ajuda/wiki/github-actions-ftp-hospedagem-compartilhada-locaweb/). Este fluxo requer FTPS explícito na porta 21 e certificado válido; não volta para FTP sem criptografia se o plano não oferecer FTPS.

1. Na Locaweb, abra o site correto e consulte **Arquivos e FTP**. Confirme o host alternativo, a pasta pública exibida dentro do acesso FTP e o endereço alternativo do site. Verifique se já há conteúdo e faça backup antes de substituí-lo.
2. No repositório, em **Settings → Secrets and variables → Actions**, crie os secrets `LOCAWEB_FTP_HOST`, `LOCAWEB_FTP_USER` e `LOCAWEB_FTP_PASSWORD`. Não compartilhe a senha por chat nem a coloque no Git. Crie a variável `LOCAWEB_REMOTE_DIR` com o caminho confirmado, por exemplo `/public_html/`; use `/` somente se o login abrir diretamente na pasta pública desse site.
3. Depois que esta branch estiver na `main`, faça a primeira execução manual em **Actions → Publicar FestDrinks na Locaweb → Run workflow**. Por padrão, pushes não publicam. O fluxo envia apenas `index.html`, `robots.txt`, `sitemap.xml`, `assets/`, `css/` e `js/`; não remove arquivos na hospedagem.
4. Confira a página no [endereço alternativo](https://www.locaweb.com.br/ajuda/wiki/tudo-sobre-os-enderecos-alternativos-hospedagem-de-sites/): layout, filtros, vídeos, formulário de orçamento e WhatsApp. Pare antes de enviar a mensagem. Confirme também o sitemap.
5. Se o teste passar, mantenha os registros de e-mail e planeje a troca apenas do apontamento web para a Locaweb. Confirme HTTPS e redirecionamento do domínio sem www para `www.festdrinkss.com.br` após a troca. Só então envie o sitemap no Search Console.
6. Após validar a publicação, defina a variável `LOCAWEB_AUTO_DEPLOY=true` para atualizar o site automaticamente quando alterações de arquivos públicos entrarem na `main`.

Não encerre o GitHub Pages na primeira etapa. Em caso de problema logo após a troca de hospedagem, restaure o apontamento web anterior. A URL canônica permanece `https://www.festdrinkss.com.br/`.

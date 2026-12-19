using System;
using System.Security.Cryptography;
using System.Text;

namespace Eldoradio.Services.Security
{
    /// <summary>
    /// Fornece serviços de criptografia para proteger dados sensíveis (senhas de streaming, tokens)
    /// utilizando a DPAPI (Data Protection API) do Windows.
    /// </summary>
    public static class DataProtectionService
    {
        private const string DpapiPrefix = "enc:dpapi:";
        private static readonly byte[] Entropy = Encoding.UTF8.GetBytes("Salamandra-Radio-Entropy-Key-v1");

        /// <summary>
        /// Criptografa uma string usando DPAPI no escopo do usuário atual.
        /// </summary>
        public static string Protect(string? plainText)
        {
            if (string.IsNullOrEmpty(plainText))
                return string.Empty;

            try
            {
                byte[] plainBytes = Encoding.UTF8.GetBytes(plainText);
                byte[] cipherBytes = ProtectedData.Protect(
                    plainBytes,
                    Entropy,
                    DataProtectionScope.CurrentUser);

                return DpapiPrefix + Convert.ToBase64String(cipherBytes);
            }
            catch (Exception ex)
            {
                LogService.Error("Falha ao proteger dados via DPAPI", ex);
                return plainText; // Fallback seguro
            }
        }

        /// <summary>
        /// Descriptografa uma string protegida via DPAPI.
        /// Se a string não contiver o prefixo criptografado, retorna o texto original (retrocompatibilidade).
        /// </summary>
        public static string Unprotect(string? cipherText)
        {
            if (string.IsNullOrEmpty(cipherText))
                return string.Empty;

            if (!cipherText.StartsWith(DpapiPrefix, StringComparison.Ordinal))
            {
                // Não está criptografado (dados legados)
                return cipherText;
            }

            try
            {
                string base64 = cipherText.Substring(DpapiPrefix.Length);
                byte[] cipherBytes = Convert.FromBase64String(base64);
                byte[] plainBytes = ProtectedData.Unprotect(
                    cipherBytes,
                    Entropy,
                    DataProtectionScope.CurrentUser);

                return Encoding.UTF8.GetString(plainBytes);
            }
            catch (Exception ex)
            {
                LogService.Error("Falha ao desproteger dados via DPAPI", ex);
                return string.Empty;
            }
        }
    }
}

using System;
using System.Drawing;
using System.Windows.Forms;
using WeifenLuo.WinFormsUI.Docking;
using WeifenLuo.WinFormsUI.ThemeVS2015;
using Eldoradio.Helpers;

namespace Eldoradio.Controls
{
    /// <summary>
    /// Painel de dockable workspace para o estúdio de radiodifusão.
    /// Permite ancorar (Left, Right, Top, Bottom, Document), destacar (Floating Window para multi-telas),
    /// agrupar em abas ou auto-ocultar (Pin/Auto-Hide) da forma que o usuário preferir.
    /// </summary>
    public class StudioDockPane : DockContent
    {
        public string PaneId { get; }

        public StudioDockPane(string paneId, string title, Control contentControl)
        {
            PaneId = paneId;
            Text = title;
            TabText = title;
            HideOnClose = true;
            BackColor = ThemeHelper.Background;
            ForeColor = ThemeHelper.TextPrimary;
            Font = ThemeHelper.FontNormal;

            contentControl.Dock = DockStyle.Fill;
            this.Controls.Add(contentControl);
        }

        protected override string GetPersistString()
        {
            return PaneId;
        }
    }
}

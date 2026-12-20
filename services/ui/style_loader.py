
import os
import streamlit as st
import streamlit.components.v1 as components
import base64


def load_css(file_path):
    if os.path.exists(file_path):
        with open(file_path, encoding="utf-8") as f:
            st.markdown(
                f"<style>{f.read()}</style>",
                unsafe_allow_html=True
            )


def inject_local_font(font_path, font_name):
    if not os.path.exists(font_path):
        return

    with open(font_path, "rb") as f:
        encoded = base64.b64encode(f.read()).decode("utf-8")

    ext = os.path.splitext(font_path)[1].lstrip(".").lower()
    fmt = {"otf": "opentype", "ttf": "truetype"}.get(ext, ext)
    mime = {"otf": "font/otf", "ttf": "font/ttf"}.get(ext, f"font/{ext}")

    st.markdown(f"""
        <style>
        @font-face {{
            font-family: '{font_name}';
            src: url('data:{mime};base64,{encoded}') format('{fmt}');
            font-weight: 100 900;
            font-style: normal;
        }}
        </style>
    """, unsafe_allow_html=True)


def inject_webrtc_styles():

    font_path = os.path.join(
        os.getcwd(), "static", "AdobeClean.otf"
    )

    if not os.path.exists(font_path):
        st.warning("AdobeClean.otf font not found!")
        return

    with open(font_path, "rb") as font_file:
        encoded_font = base64.b64encode(
            font_file.read()
        ).decode("utf-8")

    components.html(
        f"""
        <script>
        (function patchWebRTCStyles() {{

            function injectIntoIframe(iframe) {{
                try {{
                    const doc = iframe.contentDocument ||
                                iframe.contentWindow.document;

                    if (!doc || !doc.head) return;

                    // Avoid injecting the same CSS repeatedly
                    if (doc.querySelector('#webrtc-custom-styles')) return;

                    const style = doc.createElement('style');
                    style.id = 'webrtc-custom-styles';

                    style.textContent = `
                        @font-face {{
                            font-family: 'AdobeClean';
                            src: url('data:font/otf;base64,{encoded_font}')
                                 format('opentype');
                            font-weight: 100 900;
                            font-style: normal;
                        }}

                        .MuiButtonBase-root,
                        .MuiButton-root,
                        .MuiButton-contained,
                        .MuiButton-text {{
                            border-radius: 0 !important;
                            font-family: 'AdobeClean', sans-serif !important;
                            letter-spacing: 0.05em !important;
                        }}
                    `;

                    doc.head.appendChild(style);

                    console.log(
                        '[patcher] WebRTC styles injected successfully'
                    );

                }} catch (e) {{
                    console.warn(
                        '[patcher] Cannot access iframe:', e
                    );
                }}
            }}

            function findAndPatch() {{

                const parentDoc = window.parent.document;

                const iframes = parentDoc.querySelectorAll('iframe');

                iframes.forEach(iframe => {{

                    function tryPatch() {{
                        injectIntoIframe(iframe);
                    }}

                    if (
                        iframe.contentDocument &&
                        iframe.contentDocument.readyState === 'complete'
                    ) {{
                        tryPatch();
                    }} else {{
                        iframe.addEventListener(
                            'load', tryPatch, {{ once: true }}
                        );
                    }}
                }});
            }}

            // Detect iframes that appear after initial page loading
            const observer = new MutationObserver(() => {{
                findAndPatch();
            }});

            observer.observe(
                window.parent.document.body,
                {{
                    childList: true,
                    subtree: true
                }}
            );

            // Initial search
            findAndPatch();

        }})();
        </script>
        """,
        height=0
    )

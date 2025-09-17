import streamlit as st
import tempfile
import os
import json
from io import BytesIO
import pandas as pd
from pdf_parser import PDFParser
from utils.styling import load_css


def init_session_state():
    """Initialize session state variables"""
    if 'uploaded_file' not in st.session_state:
        st.session_state.uploaded_file = None
    if 'parsed_data' not in st.session_state:
        st.session_state.parsed_data = None
    if 'processing_complete' not in st.session_state:
        st.session_state.processing_complete = False


def display_file_upload():
    """Display file upload section"""
    st.markdown("### 📁 Upload PDF File")

    uploaded_file = st.file_uploader(
        "Choose a PDF file",
        type="pdf",
        help="Upload a PDF file to extract content and convert to JSON"
    )

    if uploaded_file is not None:
        st.session_state.uploaded_file = uploaded_file
        st.success(f"✅ File uploaded: {uploaded_file.name}")

        # Display file info
        col1, col2 = st.columns(2)
        with col1:
            st.info(f"**File size:** {uploaded_file.size / 1024:.2f} KB")
        with col2:
            st.info(f"**File type:** {uploaded_file.type}")

        return True
    return False


def process_pdf_file():
    """Process the uploaded PDF file"""
    if st.session_state.uploaded_file is None:
        return

    try:
        # Create temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
            tmp_file.write(st.session_state.uploaded_file.getvalue())
            tmp_path = tmp_file.name

        # Parse PDF
        parser = PDFParser()
        parsed_data = parser.extract_content_from_pdf(tmp_path)

        # Store in session state
        st.session_state.parsed_data = parsed_data
        st.session_state.processing_complete = True

        # Clean up temporary file
        os.unlink(tmp_path)

        st.success("✅ PDF parsed successfully!")

    except Exception as e:
        st.error(f"❌ Error processing PDF: {str(e)}")
        st.session_state.processing_complete = False


def display_results():
    """Display parsing results"""
    if not st.session_state.processing_complete or st.session_state.parsed_data is None:
        return

    parsed_data = st.session_state.parsed_data

    # Statistics
    total_pages = len(parsed_data['pages'])
    total_items = sum(len(page['content']) for page in parsed_data['pages'])

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total Pages", total_pages)
    with col2:
        st.metric("Total Content Items", total_items)
    with col3:
        st.metric("File Processed", "✅")

    # JSON Preview
    st.markdown("### 📊 JSON Preview")
    json_str = json.dumps(parsed_data, indent=2, ensure_ascii=False)

    with st.expander("View Full JSON Structure", expanded=False):
        st.code(json_str, language='json')

    # Download button
    json_bytes = json_str.encode('utf-8')
    st.download_button(
        label="📥 Download JSON File",
        data=json_bytes,
        file_name="extracted_content.json",
        mime="application/json",
        help="Download the extracted content as a JSON file"
    )

    # Page-by-page preview
    st.markdown("### 📄 Page Content Preview")

    for page in parsed_data['pages']:
        with st.expander(f"Page {page['page_number']} - {len(page['content'])} items"):
            for i, item in enumerate(page['content']):
                if item['type'] == 'paragraph':
                    st.markdown(f"**📝 Paragraph {i+1}** ({item['section']})")
                    st.text(item['text'][:200] + "..." if len(item['text']) > 200 else item['text'])

                elif item['type'] == 'table':
                    st.markdown(f"**📊 Table {i+1}** ({item['section']})")
                    df = pd.DataFrame(item['table_data'])
                    st.dataframe(df)

                elif item['type'] == 'chart':
                    st.markdown(f"**📈 Chart {i+1}** ({item['section']})")
                    st.info(f"Chart detected (image #{item['image_index']}) - {item['description']}")

                st.markdown("---")


def main():
    """Main Streamlit application"""

    # Load custom CSS
    st.markdown(load_css(), unsafe_allow_html=True)

    # Initialize session state
    init_session_state()

    # Header
    st.markdown('<div class="main-header">📄 PDF to JSON Parser</div>', unsafe_allow_html=True)
    st.markdown("Extract structured content from PDF files and convert to organized JSON format.")

    # Sidebar
    with st.sidebar:
        st.markdown("### ⚙️ Settings")
        st.info("""
        **Supported Features:**
        - Text paragraph extraction
        - Table detection
        - Chart detection (via embedded images)
        - Section hierarchy
        - Clean JSON output
        """)

        st.markdown("### 📋 Instructions")
        st.write("""
        1. Upload a PDF file
        2. Click 'Process PDF' 
        3. View extracted content
        4. Download JSON file
        """)

    # Main content area
    col1, col2 = st.columns([2, 1])

    with col1:
        # File upload section
        file_uploaded = display_file_upload()

        # Process button
        if file_uploaded:
            if st.button("🔄 Process PDF", type="primary", use_container_width=True):
                with st.spinner("Processing PDF... This may take a few moments."):
                    process_pdf_file()

        # Display results if processing is complete
        if st.session_state.processing_complete:
            display_results()

    with col2:
        # Features panel
        st.markdown("### 🚀 Features")
        st.info("""
        **Extracted Content Types:**
        - 📝 Paragraphs with section context
        - 📊 Tables with structured data
        - 📈 Charts (detected images)
        - 🏷️ Section hierarchy preservation
        - 📑 Page-level organization
        """)

        # Stats panel
        if st.session_state.processing_complete:
            st.markdown("### 📈 Statistics")
            parsed_data = st.session_state.parsed_data
            if parsed_data:
                total_pages = len(parsed_data['pages'])
                paragraphs = sum(1 for page in parsed_data['pages'] for item in page['content'] if item['type'] == 'paragraph')
                tables = sum(1 for page in parsed_data['pages'] for item in page['content'] if item['type'] == 'table')
                charts = sum(1 for page in parsed_data['pages'] for item in page['content'] if item['type'] == 'chart')

                st.metric("Pages Processed", total_pages)
                st.metric("Paragraphs Found", paragraphs)
                st.metric("Tables Detected", tables)
                st.metric("Charts Detected", charts)


if __name__ == "__main__":
    main()

import streamlit as st
import re
import pandas as pd
from datetime import datetime
from lxml import etree as ET
import io

# Custom CSS for body validator
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #1E3A8A;
        text-align: center;
        margin-bottom: 1rem;
    }
    .error-box {
        background-color: #FEE2E2;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #EF4444;
        margin: 1rem 0;
    }
    .warning-box {
        background-color: #FEF3C7;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #F59E0B;
        margin: 1rem 0;
    }
    .success-box {
        background-color: #D1FAE5;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #10B981;
        margin: 1rem 0;
    }
    .namespace-box {
        background-color: #E0F2FE;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #0369A1;
        margin: 1rem 0;
    }
    .type-badge {
        display: inline-block;
        padding: 0.25rem 0.75rem;
        border-radius: 1rem;
        font-size: 0.875rem;
        font-weight: 500;
        margin-right: 0.5rem;
    }
    .mathml-badge {
        background-color: #E0F2FE;
        color: #0369A1;
    }
    .tag-badge {
        background-color: #E0E7FF;
        color: #3730A3;
    }
    .namespace-badge {
        background-color: #D1FAE5;
        color: #047857;
    }
    .table-badge {
        background-color: #E0F2FE;
        color: #0369A1;
    }
    .figure-badge {
        background-color: #FCE7F3;
        color: #9D174D;
    }
    .xref-badge {
        background-color: #FEF3C7;
        color: #92400E;
    }
    .context-line {
        font-family: 'Courier New', monospace;
        background-color: #374151;
        color: white;
        padding: 0.5rem;
        border-radius: 0.25rem;
        margin: 0.5rem 0;
        white-space: pre-wrap;
        word-break: break-all;
    }
    .tag-detail {
        font-family: 'Courier New', monospace;
        background-color: #1F2937;
        color: #E5E7EB;
        padding: 0.5rem;
        border-radius: 0.25rem;
        margin: 0.25rem 0;
        font-size: 0.9rem;
    }
    .line-highlight {
        background-color: #FEF3C7;
        border-left: 3px solid #F59E0B;
        padding: 0.5rem;
        margin: 0.5rem 0;
        font-family: monospace;
    }
    .invalid-tag-box {
        background-color: #FEE2E2;
        border: 2px solid #DC2626;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 1rem 0;
        font-family: monospace;
    }
    .invalid-tag-name {
        color: #DC2626;
        font-weight: bold;
        font-size: 1.2rem;
        background-color: #FEE2E2;
        padding: 0.2rem 0.5rem;
        border-radius: 0.25rem;
        border: 1px solid #DC2626;
        display: inline-block;
    }
    /* Report button styles */
    .report-button {
        background-color: #1E3A8A;
        color: white;
        padding: 0.75rem 1.5rem;
        border-radius: 0.5rem;
        text-decoration: none;
        font-weight: 500;
        margin: 0.5rem;
        display: inline-block;
        border: none;
        cursor: pointer;
    }
    .report-button:hover {
        background-color: #2563EB;
    }
    .report-container {
        background-color: white;
        padding: 2rem;
        border-radius: 1rem;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        margin: 1rem 0;
    }
    /* Error highlight styles */
    .error-highlight-box {
        background-color: #1F2937;
        color: #E5E7EB;
        padding: 1.5rem;
        border-radius: 0.5rem;
        font-family: 'Courier New', monospace;
        margin: 1rem 0;
        border-left: 4px solid #EF4444;
    }
    .error-line {
        background-color: #FEE2E2;
        color: #991B1B;
        padding: 0.5rem;
        border-radius: 0.25rem;
        font-weight: bold;
        margin: 0.5rem 0;
    }
    .error-pointer {
        color: #EF4444;
        font-weight: bold;
        margin-left: 2rem;
    }
    .error-context {
        color: #9CA3AF;
        padding: 0.25rem 0;
    }
    .error-solution {
        background-color: #E0F2FE;
        color: #0369A1;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 1rem 0;
        border-left: 4px solid #0369A1;
    }
</style>
""", unsafe_allow_html=True)

class JATSBodyValidator:
    def __init__(self):
        # XML Namespaces required for JATS
        self.namespaces = {
            'xlink': 'http://www.w3.org/1999/xlink',
            'mml': 'http://www.w3.org/1998/Math/MathML',
            'xml': 'http://www.w3.org/XML/1998/namespace'
        }
        
        # Valid sec-type values according to JATS
        self.allowed_sec_types = ['intro', 'methods', 'results', 'discussion', 
                                  'conclusion', 'references', 'abstract']
        
        # PMC ALLOWED TAGS - Complete list of tags allowed in PMC
        # Based on PMC Tag Set documentation
        self.pmc_allowed_tags = {
            # Core inline formatting tags (explicitly mentioned in error message)
            'sub', 'sup', 'italic', 'bold', 'underline', 'overline',
            
            # Additional inline formatting tags
            'monospace', 'sc', 'roman', 'sans-serif', 'serif', 'small-caps',
            'strike', 'fixed-case', 'named-content', 'styled-content',
            'inline-formula', 'inline-graphic', 'inline-media', 'fn', 'target',
            'xref', 'ext-link', 'uri', 'email', 'abbrev', 'acronym',
            
            # Structural tags (body, sections, paragraphs)
            'body', 'sec', 'title', 'p', 'list', 'list-item', 'label',
            'caption', 'abstract', 'trans-abstract', 'kwd-group', 'kwd',
            'compound-kwd', 'nested-kwd', 'def-list', 'def-item', 'term',
            'def', 'disp-quote', 'verse-group', 'line', 'speech', 'speaker',
            
            # Table tags
            'table', 'table-wrap', 'thead', 'tbody', 'tfoot', 'tr', 'td', 'th',
            'col', 'colgroup', 'row', 'cell', 'table-wrap-foot', 'alternatives',
            
            # Figure and media tags
            'fig', 'fig-group', 'graphic', 'media', 'supplementary-material',
            'tex-math', 'mml:math', 'math', 'chem-struct', 'array',
            
            # Citation and reference tags
            'ref-list', 'ref', 'citation', 'nlm-citation', 'pub-id',
            'person-group', 'name', 'surname', 'given-names', 'prefix',
            'suffix', 'degrees', 'aff', 'institution', 'addr-line',
            'country', 'email', 'uri', 'etal', 'year', 'month', 'day',
            'article-title', 'source', 'volume', 'issue', 'fpage',
            'lpage', 'elocation-id', 'pub-date', 'date', 'season',
            
            # Affiliation and contributor tags
            'contrib', 'contrib-group', 'aff-alternatives', 'institution-wrap',
            'institution-id', 'addr-line', 'country', 'phone', 'fax',
            'aff', 'author-notes', 'corresp', 'fn-group', 'fn',
            
            # Back matter tags
            'app', 'app-group', 'ack', 'bio', 'glossary', 'notes',
            'note', 'author-comment', 'permissions', 'copyright-statement',
            'copyright-year', 'copyright-holder', 'license', 'license-p',
            
            # Funding tags
            'funding-group', 'award-group', 'funding-source', 'award-id',
            'principal-award-recipient', 'principal-investigator',
            
            # Object tags
            'boxed-text', 'chem-struct-wrap', 'code', 'disp-formula',
            'disp-formula-group', 'inline-formula', 'preformat',
            'private-char', 'sub-article', 'supplementary-material',
            
            # Milestone and break tags
            'break', 'hr', 'milestone-end', 'milestone-start',
            'overline-start', 'overline-end', 'underline-start', 'underline-end',
            
            # XLink and linking tags
            'ext-link', 'uri', 'email', 'xref', 'target', 'related-object',
            'related-article', 'object-id',
            
            # Counts and metadata tags
            'counts', 'fig-count', 'table-count', 'equation-count',
            'ref-count', 'page-count', 'word-count', 'custom-meta-group',
            'custom-meta', 'meta-name', 'meta-value',
            
            # Article metadata tags
            'article-meta', 'article-id', 'article-categories', 'series-title',
            'series-text', 'subj-group', 'subject', 'title-group',
            'article-title', 'subtitle', 'trans-title-group', 'trans-title',
            'alt-title', 'fn-group', 'aff', 'author-notes', 'pub-history',
            'event', 'event-desc', 'conference', 'conf-name', 'conf-date',
            'conf-loc', 'conf-acronym', 'conf-num', 'conf-sponsor',
            
            # Historical note: Some legacy tags are also allowed
            'center', 'code', 'kbd', 'samp', 'var', 'img', 'a', 'abbr',
            'acronym', 'b', 'blockquote', 'cite', 'del', 'dfn', 'em', 'i',
            'kbd', 'meta', 'object', 'ol', 'pre', 'q', 's', 'strike',
            'strong', 'u', 'ul', 'x'
        }
        
        # Core inline tags that are most commonly used
        self.core_inline_tags = {'sub', 'sup', 'italic', 'bold', 'underline', 'overline'}
        
        # Common inline elements (for backward compatibility)
        self.inline_elements = {
            'italic', 'bold', 'sub', 'sup', 'monospace', 'named-content', 
            'styled-content', 'xref', 'ext-link', 'uri', 'email', 'fn', 
            'label', 'abbrev', 'def', 'term', 'overline', 'underline'
        }
        
        # Table elements
        self.table_elements = {
            'table', 'thead', 'tbody', 'tfoot', 'tr', 'td', 'th'
        }
        
        # Valid ref-type values for xref
        self.valid_ref_types = ['aff', 'app', 'author-notes', 'bibr', 'boxed-text',
                                'chem', 'contrib', 'corresp', 'disp-formula', 'fig',
                                'fn', 'kwd', 'list', 'other', 'plate', 'scheme',
                                'sec', 'statement', 'supplementary-material', 'table',
                                'table-fn']
    
    def validate_body_structure(self, xml_content, filename="", auto_fix_mathml=False, auto_fix_xref=False, preserve_entities=True):
        """Main validation function for XML content with optional auto-fix options."""
        issues = []
        
        # Check if xml_content is None or empty
        if xml_content is None or not xml_content.strip():
            issues.append({
                'type': 'empty_content',
                'severity': 'error',
                'message': 'XML content is empty or contains only whitespace'
            })
            return {
                'success': False,
                'filename': filename,
                'issues': issues,
                'sections_found': 0,
                'tables_found': 0,
                'figures_found': 0,
                'mathml_elements': 0,
                'fixed_xml': None
            }
        
        # Store original content for entity preservation
        original_content = xml_content
        
        # First, check for namespace issues before parsing
        namespace_issues = self._check_namespace_issues(xml_content)
        issues.extend(namespace_issues)
        
        # Try to parse with namespace handling
        try:
            # Create a wrapper XML with namespace declarations
            wrapped_xml = self._wrap_with_namespaces(xml_content)
            
            # Parse the XML with lxml for better support
            parser = ET.XMLParser(remove_blank_text=True)
            root = ET.fromstring(wrapped_xml.encode('utf-8'), parser=parser)
            
            # Register namespaces
            for prefix, uri in self.namespaces.items():
                ET.register_namespace(prefix, uri)
            
            # Validate against allowed PMC tags
            tag_issues = self._validate_allowed_tags(root, xml_content)
            issues.extend(tag_issues)
            
            # Now perform all validations
            # 1. Validate sections and sec-type
            sections = root.findall('.//sec')
            issues.extend(self._validate_sections(sections))
            
            # 2. Validate MathML (mml:mtext warnings) with optional auto-fix
            mathml_issues, root = self._validate_mathml(root, auto_fix_mathml)
            issues.extend(mathml_issues)
            
            # 3. Validate MathML empty base/script elements
            mathml_empty_base_issues = self._validate_mathml_empty_base(root, xml_content)
            issues.extend(mathml_empty_base_issues)
            
            # 4. Validate xref elements (including rid attribute validation) with optional auto-fix
            xref_issues, root = self._validate_xref_elements(root, xml_content, auto_fix_xref)
            issues.extend(xref_issues)
            
            # 5. Validate inline tags (italic, bold, sup, sub, etc.)
            issues.extend(self._validate_inline_tags(root))
            
            # 6. Validate table structure
            issues.extend(self._validate_tables(root))
            
            # 7. Validate paragraph and title tags
            issues.extend(self._validate_paragraphs_titles(root))
            
            # 8. Check for unescaped special characters
            issues.extend(self._validate_special_characters(xml_content))
            
            # 9. Check for mismatched opening/closing tags
            issues.extend(self._validate_tag_matching(xml_content))
            
            # 10. Validate figure and table references
            issues.extend(self._validate_references(root))
            
            # 11. Validate naming consistency in graphics
            issues.extend(self._validate_naming_consistency(root, filename))
            
            # 12. Validate body hierarchy
            issues.extend(self._validate_hierarchy(root))
            
            # Generate fixed XML based on whether we want to preserve entities
            fixed_xml = None
            if auto_fix_mathml or auto_fix_xref or preserve_entities:
                if preserve_entities:
                    # For entity preservation, we need to process the XML differently
                    fixed_xml = self._generate_preserved_xml(root, original_content)
                else:
                    # Standard serialization
                    fixed_xml = ET.tostring(root, encoding='unicode', pretty_print=True)
                
                # Extract only the body content from the fixed XML
                if fixed_xml:
                    # Remove the wrapper we added
                    fixed_xml = self._extract_from_wrapper(fixed_xml)
            
            return {
                'success': len([i for i in issues if i.get('severity') == 'error']) == 0,
                'filename': filename,
                'issues': issues,
                'sections_found': len(sections),
                'tables_found': len(root.findall('.//table')),
                'figures_found': len(root.findall('.//fig')),
                'mathml_elements': len(root.findall('.//mml:math', namespaces=self.namespaces)),
                'fixed_xml': fixed_xml
            }
            
        except ET.XMLSyntaxError as e:
            # Provide detailed parse error analysis with exact error highlighting
            parse_issues = self._analyze_parse_error(xml_content, str(e))
            issues.extend(parse_issues)
            
            return {
                'success': False,
                'filename': filename,
                'issues': issues,
                'sections_found': 0,
                'tables_found': 0,
                'figures_found': 0,
                'mathml_elements': 0,
                'fixed_xml': None
            }
        except Exception as e:
            issues.append({
                'type': 'general_error',
                'severity': 'error',
                'message': f'Error during validation: {str(e)}'
            })
            
            return {
                'success': False,
                'filename': filename,
                'issues': issues,
                'sections_found': 0,
                'tables_found': 0,
                'figures_found': 0,
                'mathml_elements': 0,
                'fixed_xml': None
            }
    
    def _validate_allowed_tags(self, root, xml_content):
        """
        Validate that only allowed PMC tags are used.
        Uses the comprehensive self.pmc_allowed_tags set which includes all tags allowed by PMC.
        """
        issues = []
        
        # Split content into lines for line number tracking
        lines = xml_content.split('\n')
        
        # Use a set to track unique invalid tags found
        invalid_tags_found = set()
        
        # Walk through all elements in the tree
        for elem in root.iter():
            # Get the tag name without namespace
            tag = elem.tag
            if isinstance(tag, str):
                # Remove namespace if present
                if '}' in tag:
                    tag = tag.split('}')[-1]
                
                # Check if this is a MathML element (these are allowed in mml namespace)
                is_mathml = False
                if hasattr(elem, 'tag') and elem.tag is not None:
                    tag_str = str(elem.tag)
                    if 'mml' in tag_str or '{http://www.w3.org/1998/Math/MathML}' in tag_str:
                        is_mathml = True
                
                # MathML elements are allowed (they're in the mml namespace)
                if is_mathml:
                    continue
                
                # Skip root element (we added wrapper)
                if tag == 'root':
                    continue
                
                # Check if tag is in the comprehensive allowed list
                if tag not in self.pmc_allowed_tags:
                    invalid_tags_found.add(tag)
                    
                    # Try to find line number
                    elem_str = ET.tostring(elem, encoding='unicode')
                    line_num = self._find_line_number(elem_str, lines)
                    
                    # Get context
                    context_start = max(0, elem_str.find(f'<{tag}') - 30)
                    context_end = min(len(elem_str), elem_str.find(f'<{tag}') + len(tag) + 50)
                    context = elem_str[context_start:context_end]
                    
                    issues.append({
                        'type': 'invalid_tag',
                        'severity': 'error',
                        'message': f'Invalid tag found: "{tag}" is not allowed',
                        'element': tag,
                        'line': line_num,
                        'context': context,
                        'suggestion': f'Remove or replace the "{tag}" tag with allowed tags from PMC. Core inline tags: {", ".join(sorted(self.core_inline_tags))}'
                    })
        
        # Also check for tags in raw content using regex to catch malformed ones
        # Find all XML-like tags
        tag_pattern = r'<([a-zA-Z][a-zA-Z0-9\-_:]*)[\s>]'
        matches = re.finditer(tag_pattern, xml_content)
        
        for match in matches:
            tag_name = match.group(1)
            
            # Skip processing instructions and comments
            if tag_name.startswith('?') or tag_name.startswith('!'):
                continue
            
            # Skip namespace prefixes in the tag name
            if ':' in tag_name:
                prefix, local_name = tag_name.split(':', 1)
                # If it's a known namespace prefix like mml:, it's allowed
                if prefix in self.namespaces:
                    continue
            
            # Check if tag is in allowed list (including self-closing tags)
            if tag_name not in self.pmc_allowed_tags and tag_name not in invalid_tags_found:
                # Find line number
                line_num = self._find_line_number_for_tag(tag_name, match.start(), lines)
                
                # Get context
                start = max(0, match.start() - 30)
                end = min(len(xml_content), match.end() + 50)
                context = xml_content[start:end]
                
                issues.append({
                    'type': 'invalid_tag',
                    'severity': 'error',
                    'message': f'Invalid tag found: "<{tag_name}>" is not allowed',
                    'element': tag_name,
                    'line': line_num,
                    'context': context,
                    'suggestion': f'Remove or replace the "<{tag_name}>" tag with allowed tags from PMC. Core inline tags: {", ".join(sorted(self.core_inline_tags))}'
                })
        
        return issues
    
    def _find_line_number_for_tag(self, tag_name, position, lines):
        """Find line number for a tag at given position."""
        char_count = 0
        for i, line in enumerate(lines, 1):
            char_count += len(line) + 1  # +1 for newline
            if char_count > position:
                return i
        return 0
    
    def _wrap_with_namespaces(self, xml_content):
        """Wrap XML content with necessary namespace declarations."""
        # Common JATS namespace declarations
        namespace_decls = [
            'xmlns:xlink="http://www.w3.org/1999/xlink"',
            'xmlns:mml="http://www.w3.org/1998/Math/MathML"',
            'xmlns:xml="http://www.w3.org/XML/1998/namespace"'
        ]
        
        # Check if content already has <body> tag
        if '<body>' in xml_content or '<body ' in xml_content:
            # It's already a body fragment, wrap it
            wrapped = f'<root {" ".join(namespace_decls)}>{xml_content}</root>'
        else:
            # Assume it's body content without body tag
            wrapped = f'<root {" ".join(namespace_decls)}><body>{xml_content}</body></root>'
        
        return wrapped
    
    def _check_namespace_issues(self, xml_content):
        """Check for namespace prefix issues before parsing."""
        issues = []
        
        # Check if xml_content is None or empty
        if xml_content is None or not xml_content.strip():
            return issues
            
        lines = xml_content.split('\n')
        
        for line_num, line in enumerate(lines, 1):
            # Look for namespace prefixes in the line
            prefix_pattern = r'([a-zA-Z]+):[a-zA-Z]'
            matches = list(re.finditer(prefix_pattern, line))
            
            for match in matches:
                prefix = match.group(1)
                
                # Skip known prefixes that should be declared
                if prefix in ['xlink', 'mml', 'xml']:
                    # Check if this prefix is declared in the line or above
                    if not self._is_prefix_declared(prefix, lines, line_num):
                        # Find column position
                        col_pos = match.start() + 1
                        
                        # Get context
                        start_context = max(0, col_pos - 50)
                        end_context = min(len(line), col_pos + 50)
                        context = line[start_context:end_context]
                        
                        issues.append({
                            'type': 'unbound_namespace_prefix',
                            'severity': 'error',
                            'message': f'Unbound namespace prefix: "{prefix}:"',
                            'line': line_num,
                            'column': col_pos,
                            'context': context,
                            'suggestion': f'Add namespace declaration: xmlns:{prefix}="..." or declare in root element'
                        })
        
        return issues
    
    def _is_prefix_declared(self, prefix, lines, current_line_num):
        """Check if a namespace prefix is declared."""
        # Look for xmlns declarations
        for i, line in enumerate(lines[:current_line_num]):
            if f'xmlns:{prefix}=' in line or f'xmlns="{self.namespaces.get(prefix, "")}"' in line:
                return True
        
        # Also check in current line
        if current_line_num <= len(lines):
            current_line = lines[current_line_num - 1]
            if f'xmlns:{prefix}=' in current_line or f'xmlns="{self.namespaces.get(prefix, "")}"' in current_line:
                return True
        
        return False
    
    def _analyze_parse_error(self, xml_content, error_msg):
        """Analyze XML parse error in detail with exact error highlighting."""
        issues = []
        
        # Check if xml_content is None
        if xml_content is None:
            issues.append({
                'type': 'parse_error',
                'severity': 'error',
                'message': 'XML content is None, cannot parse'
            })
            return issues
        
        # Extract line and column from error message
        line_match = re.search(r'line (\d+)', error_msg)
        col_match = re.search(r'column (\d+)', error_msg)
        
        if line_match and col_match:
            line_num = int(line_match.group(1))
            col_num = int(col_match.group(1))
            
            # Get the lines
            lines = xml_content.split('\n')
            
            if 0 < line_num <= len(lines):
                error_line = lines[line_num - 1]
                
                # Get context around the error
                start_context = max(0, col_num - 50)
                end_context = min(len(error_line), col_num + 50)
                context = error_line[start_context:end_context]
                
                # Try to find the actual problematic tag by scanning backwards
                # Look for unclosed tags before this position
                problematic_tag = self._find_problematic_tag(xml_content, line_num, col_num, error_msg)
                
                # Create enhanced error highlighting
                highlighted_error = self._highlight_exact_error(xml_content, line_num, col_num, error_msg, problematic_tag)
                
                # Check for common issues
                if 'unbound prefix' in error_msg:
                    # Find the prefix causing the issue
                    prefix_match = re.search(r"prefix '([^']+)'", error_msg)
                    if prefix_match:
                        prefix = prefix_match.group(1)
                        issues.append({
                            'type': 'namespace_error',
                            'severity': 'error',
                            'message': f'Undefined namespace prefix: "{prefix}:"',
                            'line': line_num,
                            'column': col_num,
                            'context': context,
                            'highlighted_error': highlighted_error,
                            'problematic_tag': problematic_tag,
                            'suggestion': f'Add namespace declaration: xmlns:{prefix}="http://www.w3.org/1999/xlink" (if xlink) or xmlns:{prefix}="http://www.w3.org/1998/Math/MathML" (if mml)'
                        })
                
                # Check for tag mismatch errors
                elif 'mismatch' in error_msg.lower():
                    # Extract the tag names from the error if possible
                    tag_match = re.search(r'<([^>]+)>', error_msg)
                    if tag_match:
                        tag_name = tag_match.group(1)
                        
                        # Provide specific suggestion for xref tag issues
                        if 'xref' in error_msg or (problematic_tag and 'xref' in problematic_tag):
                            # Try to find the actual unclosed xref tag
                            unclosed_xref = self._find_unclosed_xref(xml_content, line_num)
                            
                            issues.append({
                                'type': 'parse_error',
                                'severity': 'error',
                                'message': f'XML parsing failed: {error_msg}',
                                'line': line_num,
                                'column': col_num,
                                'context': context,
                                'highlighted_error': highlighted_error,
                                'problematic_tag': problematic_tag or unclosed_xref,
                                'suggestion': f'Found unclosed xref tag: {unclosed_xref or "<xref>"}. It should be closed with </xref> not <xref>. Correct syntax: <xref ref-type="bibr" rid="b6">6</xref>'
                            })
                        else:
                            issues.append({
                                'type': 'parse_error',
                                'severity': 'error',
                                'message': f'XML parsing failed: {error_msg}',
                                'line': line_num,
                                'column': col_num,
                                'context': context,
                                'highlighted_error': highlighted_error,
                                'problematic_tag': problematic_tag,
                                'suggestion': f'Check the <{tag_name}> tag. Make sure it is properly closed with </{tag_name}> and that all tags are correctly nested.'
                            })
                    else:
                        # Try to identify the problematic tag by looking at the error line
                        # Find the tag near the error column
                        tags_before = re.findall(r'<([^>]+)>', error_line[:col_num])
                        if tags_before:
                            last_tag = tags_before[-1]
                            if '/' not in last_tag:  # Opening tag
                                issues.append({
                                    'type': 'parse_error',
                                    'severity': 'error',
                                    'message': f'XML parsing failed: {error_msg}',
                                    'line': line_num,
                                    'column': col_num,
                                    'context': context,
                                    'highlighted_error': highlighted_error,
                                    'problematic_tag': f'<{last_tag}>',
                                    'suggestion': f'The <{last_tag}> tag near column {col_num} may be unclosed. Check if it has a matching closing tag.'
                                })
                            else:
                                issues.append({
                                    'type': 'parse_error',
                                    'severity': 'error',
                                    'message': f'XML parsing failed: {error_msg}',
                                    'line': line_num,
                                    'column': col_num,
                                    'context': context,
                                    'highlighted_error': highlighted_error,
                                    'problematic_tag': problematic_tag
                                })
                        else:
                            issues.append({
                                'type': 'parse_error',
                                'severity': 'error',
                                'message': f'XML parsing failed: {error_msg}',
                                'line': line_num,
                                'column': col_num,
                                'context': context,
                                'highlighted_error': highlighted_error,
                                'problematic_tag': problematic_tag
                            })
                
                # General parse error
                else:
                    issues.append({
                        'type': 'parse_error',
                        'severity': 'error',
                        'message': f'XML parsing failed: {error_msg}',
                        'line': line_num,
                        'column': col_num,
                        'context': context,
                        'highlighted_error': highlighted_error,
                        'problematic_tag': problematic_tag
                    })
        
        return issues
    
    def _find_problematic_tag(self, xml_content, error_line_num, error_col_num, error_msg):
        """
        Find the actual problematic tag by analyzing the XML content.
        This helps when the parser reports the error at a different location.
        """
        lines = xml_content.split('\n')
        
        # Look for unclosed xref tags in the vicinity
        xref_pattern = r'<xref[^>]*>([^<]*)<xref>'
        
        for i, line in enumerate(lines, 1):
            # Look for the pattern of unclosed xref tag
            matches = re.finditer(xref_pattern, line)
            for match in matches:
                tag_content = match.group(0)
                if '<xref>' in tag_content and '</xref>' not in tag_content:
                    return f"<xref> tag without proper closing at line {i}: ...{tag_content}..."
        
        # Look for any tag that's opened but not properly closed
        # This is a simplified check - find patterns like <tag>text<tag> instead of <tag>text</tag>
        tag_pattern = r'<([a-zA-Z][a-zA-Z0-9\-_:]*)>([^<]*)<\1>'
        
        for i, line in enumerate(lines, 1):
            matches = re.finditer(tag_pattern, line)
            for match in matches:
                tag_name = match.group(1)
                tag_content = match.group(0)
                return f"Unclosed <{tag_name}> tag at line {i}: ...{tag_content}..."
        
        # If no specific pattern found, check the error line context
        if error_line_num <= len(lines):
            error_line = lines[error_line_num - 1]
            
            # Look for xref tags in the error line
            xref_matches = re.finditer(r'<xref[^>]*>', error_line)
            for match in xref_matches:
                xref_start = match.start()
                # Check if there's a corresponding closing tag
                rest_of_line = error_line[match.end():]
                if '</xref>' not in rest_of_line and '<xref>' in rest_of_line:
                    return f"<xref> tag at position {xref_start} is unclosed"
        
        return None
    
    def _find_unclosed_xref(self, xml_content, approx_line):
        """
        Specifically look for unclosed xref tags in the XML content.
        """
        lines = xml_content.split('\n')
        
        # Look in the vicinity of the error line (5 lines before and after)
        start_line = max(0, approx_line - 5)
        end_line = min(len(lines), approx_line + 5)
        
        for i in range(start_line, end_line):
            line = lines[i]
            
            # Look for pattern: <xref ...>...</xref> vs <xref ...>...<xref>
            xref_open_matches = list(re.finditer(r'<xref[^>]*>', line))
            
            for match in xref_open_matches:
                # Check if this opening tag has a proper closing
                after_tag = line[match.end():]
                
                # Count xref tags in the rest of the line
                remaining_opens = len(re.findall(r'<xref[^>]*>', after_tag))
                remaining_closes = len(re.findall(r'</xref>', after_tag))
                
                # If there's an imbalance and we see <xref> without </xref>
                if remaining_opens > remaining_closes:
                    # Extract the problematic part
                    start_pos = max(0, match.start() - 20)
                    end_pos = min(len(line), match.end() + 30)
                    context = line[start_pos:end_pos]
                    
                    # Check if there's another xref opening without proper closing
                    if re.search(r'<xref[^>]*>[^<]*<xref>', line[match.start():]):
                        return f"Found unclosed xref tag at line {i+1}: ...{context}..."
        
        return None
    
    def _highlight_exact_error(self, xml_content, line_num, column_num, error_msg, problematic_tag=None):
        """
        Highlight the exact error location in the XML content.
        Returns a formatted string with the error highlighted and context lines.
        """
        lines = xml_content.split('\n')
        
        if line_num <= 0 or line_num > len(lines):
            return f"Error at line {line_num}, column {column_num}: {error_msg}"
        
        # Get the error line
        error_line = lines[line_num - 1]
        
        # Build the highlighted output
        result = []
        result.append("=" * 60)
        result.append("🔴 XML PARSE ERROR DETECTED")
        result.append("=" * 60)
        result.append(f"Error: {error_msg}")
        result.append(f"Location: Line {line_num}, Column {column_num}")
        
        if problematic_tag:
            result.append(f"🔍 Problematic tag: {problematic_tag}")
        
        result.append("-" * 60)
        
        # Show context lines (2 lines before and after if available)
        start_line = max(0, line_num - 3)
        end_line = min(len(lines), line_num + 2)
        
        for i in range(start_line, end_line):
            line_number = i + 1
            line_content = lines[i]
            
            if line_number == line_num:
                # This is the error line - highlight it
                result.append(f"👉 Line {line_number}: {line_content}")
                
                # Create a pointer line showing the exact column
                pointer = " " * (len(f"👉 Line {line_number}: ") + column_num - 1) + "⬆️"
                result.append(pointer)
                
                # Extract the problematic token if possible
                # Find the tag or text around the error position
                start_pos = max(0, column_num - 20)
                end_pos = min(len(line_content), column_num + 20)
                context_snippet = line_content[start_pos:end_pos]
                
                if context_snippet:
                    result.append(f"\n📌 Problem area: ...{context_snippet}...")
                    
                    # Try to identify the specific tag causing the issue
                    # Look for opening tags before the error position
                    tag_pattern = r'<([^>]*)>'
                    matches = list(re.finditer(tag_pattern, line_content))
                    
                    for match in matches:
                        tag_start = match.start()
                        tag_end = match.end()
                        if tag_start <= column_num <= tag_end:
                            tag_content = match.group(0)
                            if '<' in tag_content and '>' in tag_content:
                                if '/' not in tag_content[1:]:  # Opening tag
                                    result.append(f"🔍 Possibly unclosed opening tag: {tag_content}")
                                else:  # Closing tag
                                    result.append(f"🔍 Possibly mismatched closing tag: {tag_content}")
                            break
            else:
                # Context line
                result.append(f"   Line {line_number}: {line_content}")
        
        # Extract the problematic element from the error message
        if 'mismatch' in error_msg.lower():
            # Try to extract the tag names from the error
            tag_match = re.search(r'<([^>]+)>', error_msg)
            if tag_match:
                tag_name = tag_match.group(1)
                result.append(f"\n💡 This error usually occurs when:")
                result.append(f"   • A tag is opened but not properly closed")
                result.append(f"   • A closing tag is misspelled or missing the '/'")
                result.append(f"   • Tags are nested incorrectly")
                result.append(f"\n   Example of correct syntax:")
                result.append(f"   <{tag_name}>content</{tag_name}>")
                
                # Special handling for xref tags
                if 'xref' in tag_name or 'xref' in error_msg or (problematic_tag and 'xref' in problematic_tag):
                    result.append(f"\n   For xref tags, the correct syntax is:")
                    result.append(f"   <xref ref-type=\"bibr\" rid=\"b6\">6</xref>")
                    result.append(f"   NOT: <xref ref-type=\"bibr\" rid=\"b6\">6<xref>")
        
        result.append("=" * 60)
        
        return "\n".join(result)
    
    def _validate_sections(self, sections):
        """Validate section structure and sec-type attributes."""
        issues = []
        section_numbers = []
        
        for i, sec in enumerate(sections):
            sec_id = sec.get('id', f'section_{i+1}')
            sec_type = sec.get('sec-type', '')
            
            # Check sec-type validity
            if sec_type and sec_type not in self.allowed_sec_types:
                issues.append({
                    'type': 'invalid_sec_type',
                    'severity': 'error',
                    'message': f'Invalid sec-type: "{sec_type}"',
                    'element': 'sec',
                    'id': sec_id,
                    'expected': self.allowed_sec_types
                })
            
            # Check section has title
            title = sec.find('title')
            if title is None:
                issues.append({
                    'type': 'missing_title',
                    'severity': 'error',
                    'message': 'Section missing title element',
                    'element': 'sec',
                    'id': sec_id
                })
            
            # Extract section number from title for sequence checking
            if title is not None and title.text:
                match = re.search(r'^(\d+(\.\d+)*)\.', title.text.strip())
                if match:
                    section_numbers.append({
                        'id': sec_id,
                        'number': match.group(1),
                        'title': title.text
                    })
        
        return issues
    
    def _validate_xref_elements(self, root, xml_content, auto_fix=False):
        """
        Validate xref elements for proper rid attribute format.
        Specifically checks for spaces in rid values (like "b 21" instead of "b21").
        """
        issues = []
        
        try:
            # Find all xref elements
            xrefs = root.findall('.//xref')
            
            # Split content into lines for line number tracking
            lines = xml_content.split('\n')
            
            for xref in xrefs:
                rid = xref.get('rid', '')
                ref_type = xref.get('ref-type', '')
                
                if not rid:
                    continue
                
                # Check if rid contains spaces (invalid in XML IDs)
                if ' ' in rid:
                    # Try to find line number
                    xref_str = ET.tostring(xref, encoding='unicode')
                    line_num = self._find_line_number(xref_str, lines)
                    
                    # Get context for display
                    context_start = max(0, xref_str.find(rid) - 20)
                    context_end = min(len(xref_str), xref_str.find(rid) + len(rid) + 20)
                    context = xref_str[context_start:context_end]
                    
                    # Create the issue
                    issues.append({
                        'type': 'invalid_xref_rid',
                        'severity': 'error',
                        'message': f'Invalid rid attribute in xref: "{rid}" contains spaces',
                        'element': 'xref',
                        'ref_type': ref_type,
                        'rid': rid,
                        'line': line_num,
                        'context': context,
                        'suggestion': f'Remove spaces from rid value. Should be "{rid.replace(" ", "")}"'
                    })
                    
                    # Auto-fix: Remove spaces from rid
                    if auto_fix:
                        fixed_rid = rid.replace(' ', '')
                        xref.set('rid', fixed_rid)
                
                # Check if rid starts with a number (should typically start with a letter)
                if rid and rid[0].isdigit():
                    issues.append({
                        'type': 'xref_rid_starts_with_number',
                        'severity': 'warning',
                        'message': f'xref rid "{rid}" starts with a number, which may cause issues',
                        'element': 'xref',
                        'ref_type': ref_type,
                        'rid': rid,
                        'suggestion': 'Consider prefixing with a letter (e.g., "b21" instead of "21")'
                    })
                
                # Check for empty rid
                if rid.strip() == '':
                    issues.append({
                        'type': 'empty_xref_rid',
                        'severity': 'error',
                        'message': 'xref element has empty rid attribute',
                        'element': 'xref',
                        'ref_type': ref_type,
                        'suggestion': 'Add a valid rid value'
                    })
                
                # Validate ref-type if present
                if ref_type and ref_type not in self.valid_ref_types:
                    issues.append({
                        'type': 'invalid_ref_type',
                        'severity': 'warning',
                        'message': f'Invalid ref-type: "{ref_type}"',
                        'element': 'xref',
                        'rid': rid,
                        'expected': self.valid_ref_types[:10] + ['...']  # Show first 10 for brevity
                    })
                
                # Check for common pattern: bibr references should have "b" prefix followed by number
                if ref_type == 'bibr' and rid:
                    # Check if it matches pattern like "b21" or "b21-b23"
                    bibr_pattern = r'^b\d+(-\d+)?$'
                    if not re.match(bibr_pattern, rid):
                        # But don't warn if it's already been flagged for spaces
                        if ' ' not in rid:
                            issues.append({
                                'type': 'bibr_rid_format',
                                'severity': 'warning',
                                'message': f'bibr reference "{rid}" may not follow standard format (e.g., "b21" or "b21-b23")',
                                'element': 'xref',
                                'ref_type': ref_type,
                                'rid': rid,
                                'suggestion': 'Consider using format like "b21" for single reference or "b21-b23" for range'
                            })
        
        except Exception as e:
            issues.append({
                'type': 'xref_validation_error',
                'severity': 'error',
                'message': f'Error validating xref elements: {str(e)}'
            })
        
        return issues, root
    
    def _validate_mathml(self, root, auto_fix=False):
        """Validate MathML elements, especially mml:mtext repetition warnings with optional auto-fix."""
        issues = []
        
        try:
            # Find all MathML elements
            math_elements = root.findall('.//mml:math', namespaces=self.namespaces)
            
            for math in math_elements:
                math_id = math.get('id', 'unknown')
                
                # Find all mml:mtext elements within this math element
                mtext_elements = math.findall('.//mml:mtext', namespaces=self.namespaces)
                
                # Only check for consecutive elements if there are at least 2
                if len(mtext_elements) >= 2:
                    # Group mtext elements by their parent to check siblings
                    parent_dict = {}
                    for mtext in mtext_elements:
                        parent = mtext.getparent()
                        if parent not in parent_dict:
                            parent_dict[parent] = []
                        parent_dict[parent].append(mtext)
                    
                    # Check each parent's children for consecutive mtext elements
                    for parent, children in parent_dict.items():
                        # Get all children of this parent that are mtext elements
                        # We need to check their actual position in the parent's child list
                        all_children = list(parent)
                        mtext_indices = [i for i, child in enumerate(all_children) 
                                       if self._is_mml_element(child, 'mtext')]
                        
                        # Check for consecutive indices
                        consecutive_pairs = []
                        for i in range(len(mtext_indices) - 1):
                            if mtext_indices[i + 1] == mtext_indices[i] + 1:
                                consecutive_pairs.append((mtext_indices[i], mtext_indices[i + 1]))
                        
                        if consecutive_pairs:
                            for idx1, idx2 in consecutive_pairs:
                                current = all_children[idx1]
                                next_elem = all_children[idx2]
                                
                                # Check if there's only whitespace between them
                                current_tail = current.tail.strip() if current.tail else ''
                                if not current_tail or current_tail.isspace():
                                    issues.append({
                                        'type': 'mathml_mtext_repeat',
                                        'severity': 'warning',
                                        'message': 'Consecutive mml:mtext elements detected. They should be combined into a single mml:mtext.',
                                        'element': 'mml:mtext',
                                        'id': math_id,
                                        'suggestion': 'Combine consecutive mml:mtext elements into one'
                                    })
                                    
                                    # Auto-fix: Merge consecutive mml:mtext elements
                                    if auto_fix:
                                        # Merge text content
                                        current_text = current.text or ''
                                        next_text = next_elem.text or ''
                                        
                                        # Add a space between if both have content
                                        if current_text and next_text:
                                            merged_text = current_text + ' ' + next_text
                                        else:
                                            merged_text = current_text + next_text
                                        
                                        # Preserve any existing tail from next element
                                        next_tail = next_elem.tail or ''
                                        
                                        # Update current element
                                        current.text = merged_text
                                        current.tail = next_tail
                                        
                                        # Remove the next element
                                        parent.remove(next_elem)
                
                # Check for empty mml:mtext or those with only spaces
                for mtext in mtext_elements:
                    if mtext.text is None or mtext.text.strip() == '':
                        issues.append({
                            'type': 'empty_mathml_mtext',
                            'severity': 'warning',
                            'message': 'Empty or whitespace-only mml:mtext element',
                            'element': 'mml:mtext',
                            'id': math_id
                        })
                        
                        # Auto-fix: Remove empty mml:mtext elements
                        if auto_fix:
                            parent = mtext.getparent()
                            if parent is not None:
                                parent.remove(mtext)
        
        except Exception as e:
            issues.append({
                'type': 'mathml_error',
                'severity': 'error',
                'message': f'Error validating MathML: {str(e)}'
            })
        
        return issues, root
    
    def _is_mml_element(self, element, local_name):
        """Check if an element is a MathML element with the given local name."""
        if element is None:
            return False
        
        tag = element.tag
        if isinstance(tag, str):
            # Check if it's in the mml namespace
            if tag.startswith(f'{{{self.namespaces["mml"]}}}'):
                local = tag.split('}')[-1]
                return local == local_name
            # Also check for prefixed form
            elif tag == f'mml:{local_name}':
                return True
        return False
    
    def _validate_mathml_empty_base(self, root, xml_content):
        """Validate MathML elements for empty base expressions in msub, msup, msubsup, etc."""
        issues = []
        
        try:
            # Elements that require non-empty base expressions
            script_elements = ['msub', 'msup', 'msubsup', 'mmultiscripts', 'munder', 'mover', 'munderover']
            
            # Split content into lines for line number tracking
            lines = xml_content.split('\n')
            
            for elem_name in script_elements:
                # Find all elements with this name in the mml namespace
                elements = root.findall(f'.//mml:{elem_name}', namespaces=self.namespaces)
                
                for elem in elements:
                    # Get the first child - this should be the base expression
                    children = list(elem)
                    
                    if not children:
                        # No children at all - definitely empty base
                        # Try to find line number
                        elem_str = ET.tostring(elem, encoding='unicode')
                        line_num = self._find_line_number(elem_str, lines)
                        
                        # Find parent math element for ID
                        math_parent = elem.xpath('ancestor::mml:math', namespaces=self.namespaces)
                        math_id = math_parent[0].get('id', 'unknown') if math_parent else 'unknown'
                        
                        issues.append({
                            'type': 'mathml_empty_base',
                            'severity': 'warning',
                            'message': f'MathML element {elem_name} must not have an empty base expression',
                            'element': f'mml:{elem_name}',
                            'id': math_id,
                            'line': line_num,
                            'suggestion': f'Add a base expression as the first child of <mml:{elem_name}>'
                        })
                        continue
                    
                    # Check if first child is empty (no text and no children)
                    first_child = children[0]
                    is_empty = (first_child.text is None or first_child.text.strip() == '') and len(first_child) == 0
                    
                    if is_empty:
                        # Find line number
                        elem_str = ET.tostring(elem, encoding='unicode')
                        line_num = self._find_line_number(elem_str, lines)
                        
                        # Find parent math element for ID
                        math_parent = elem.xpath('ancestor::mml:math', namespaces=self.namespaces)
                        math_id = math_parent[0].get('id', 'unknown') if math_parent else 'unknown'
                        
                        issues.append({
                            'type': 'mathml_empty_base',
                            'severity': 'warning',
                            'message': f'MathML element {elem_name} must not have an empty base expression',
                            'element': f'mml:{elem_name}',
                            'id': math_id,
                            'line': line_num,
                            'suggestion': f'The first child of <mml:{elem_name}> (the base) should contain a valid MathML expression'
                        })
        
        except Exception as e:
            issues.append({
                'type': 'mathml_empty_base_error',
                'severity': 'error',
                'message': f'Error validating MathML empty base: {str(e)}'
            })
        
        return issues
    
    def _find_line_number(self, element_str, lines):
        """Find approximate line number of an element in the XML content."""
        for i, line in enumerate(lines, 1):
            if element_str.strip() in line or element_str.replace(' ', '').replace('\n', '') in line.replace(' ', '').replace('\n', ''):
                return i
        return 0
    
    def _validate_inline_tags(self, root):
        """Validate inline tags for proper opening/closing and nesting."""
        issues = []
        
        for tag_name in self.inline_elements:
            try:
                elements = root.findall(f'.//{tag_name}')
                
                for elem in elements:
                    elem_str = ET.tostring(elem, encoding='unicode', method='xml')
                    elem_id = elem.get('id', 'unknown')
                    
                    # Check for empty content
                    if elem.text is None and len(elem) == 0:
                        issues.append({
                            'type': 'empty_inline_tag',
                            'severity': 'warning',
                            'message': f'Empty <{tag_name}> tag',
                            'element': tag_name,
                            'id': elem_id
                        })
                    
                    # Check for common malformed closing patterns
                    if elem.tail:
                        # Look for patterns like "<italic>text<italic>" in tail
                        malformed_pattern = rf'<{tag_name}>[^<]*<{tag_name}>'
                        if re.search(malformed_pattern, elem.tail, re.IGNORECASE):
                            issues.append({
                                'type': 'malformed_closing',
                                'severity': 'error',
                                'message': f'Possible incorrect closing of <{tag_name}> tag',
                                'element': tag_name,
                                'id': elem_id,
                                'suggestion': f'Should be closed with </{tag_name}> not <{tag_name}>'
                            })
            except Exception as e:
                issues.append({
                    'type': 'inline_tag_error',
                    'severity': 'warning',
                    'message': f'Error checking <{tag_name}> tags: {str(e)}'
                })
        
        return issues
    
    def _validate_tables(self, root):
        """Validate table structure and elements."""
        issues = []
        
        try:
            tables = root.findall('.//table')
            
            for table in tables:
                table_id = table.get('id', 'unknown')
                
                # Check for proper table structure
                thead = table.find('thead')
                tbody = table.find('tbody')
                
                # Check for mixed td/th in same row
                for tr in table.findall('.//tr'):
                    has_td = len(tr.findall('td')) > 0
                    has_th = len(tr.findall('th')) > 0
                    
                    if has_td and has_th:
                        issues.append({
                            'type': 'mixed_table_cells',
                            'severity': 'error',
                            'message': 'Mixed <td> and <th> elements in same table row',
                            'element': 'tr',
                            'id': table_id
                        })
                
                # Check for table-wrap-foot which is a valid PMC tag
                table_wrap_foot = table.find('.//table-wrap-foot')
                if table_wrap_foot is not None:
                    # This is actually valid, but we'll just note it's present
                    pass
                    
        except Exception as e:
            issues.append({
                'type': 'table_error',
                'severity': 'error',
                'message': f'Error validating tables: {str(e)}'
            })
        
        return issues
    
    def _validate_paragraphs_titles(self, root):
        """Validate <p> and <title> elements."""
        issues = []
        
        try:
            # Check for empty paragraphs
            paragraphs = root.findall('.//p')
            for p in paragraphs:
                if p.text is None and len(p) == 0:
                    issues.append({
                        'type': 'empty_paragraph',
                        'severity': 'warning',
                        'message': 'Empty paragraph found',
                        'element': 'p'
                    })
        except Exception as e:
            issues.append({
                'type': 'paragraph_error',
                'severity': 'warning',
                'message': f'Error checking paragraphs: {str(e)}'
            })
        
        return issues
    
    def _validate_special_characters(self, content):
        """Check for unescaped special characters."""
        issues = []
        
        # Check if content is None
        if content is None:
            return issues
            
        # Find unescaped ampersands that aren't part of valid entities
        pattern = r'&(?!amp;|lt;|gt;|quot;|apos;|#x?[0-9a-fA-F]+;)'
        matches = list(re.finditer(pattern, content))
        
        for match in matches:
            start = max(0, match.start() - 50)
            end = min(len(content), match.end() + 50)
            context = content[start:end]
            
            issues.append({
                'type': 'unescaped_ampersand',
                'severity': 'error',
                'message': 'Unescaped ampersand found',
                'context': context,
                'position': match.start()
            })
        
        return issues
    
    def _validate_tag_matching(self, content):
        """Check for mismatched opening/closing tags."""
        issues = []
        
        # Check if content is None
        if content is None:
            return issues
            
        # Common tag matching patterns
        tag_pairs = [
            (r'<italic>([^<]+)<italic>', 'italic'),
            (r'<bold>([^<]+)<bold>', 'bold'),
            (r'<sup>([^<]+)<sup>', 'sup'),
            (r'<sub>([^<]+)<sub>', 'sub'),
            (r'<underline>([^<]+)<underline>', 'underline'),
            (r'<overline>([^<]+)<overline>', 'overline'),
            (r'<p>([^<]+)<p>', 'p'),
            (r'<title>([^<]+)<title>', 'title'),
            (r'<sec[^>]*>([^<]+)<sec>', 'sec'),
            (r'<td[^>]*>([^<]+)<td>', 'td'),
            (r'<th[^>]*>([^<]+)<th>', 'th'),
            (r'<tr[^>]*>([^<]+)<tr>', 'tr')
        ]
        
        for pattern, tag_name in tag_pairs:
            matches = list(re.finditer(pattern, content, re.IGNORECASE | re.DOTALL))
            for match in matches:
                start = max(0, match.start() - 50)
                end = min(len(content), match.end() + 50)
                context = content[start:end]
                
                issues.append({
                    'type': 'mismatched_tag',
                    'severity': 'error',
                    'message': f'<{tag_name}> tag closed incorrectly with <{tag_name}> instead of </{tag_name}>',
                    'element': tag_name,
                    'context': context,
                    'suggestion': f'Replace second <{tag_name}> with </{tag_name}>'
                })
        
        return issues
    
    def _validate_references(self, root):
        """Validate figure and table references."""
        issues = []
        
        try:
            # Collect all figure and table IDs
            all_fig_ids = [fig.get('id') for fig in root.findall('.//fig') if fig.get('id')]
            all_table_ids = [table.get('id') for table in root.findall('.//table-wrap') if table.get('id')]
            all_sec_ids = [sec.get('id') for sec in root.findall('.//sec') if sec.get('id')]
            
            # Check xref elements
            xrefs = root.findall('.//xref')
            for xref in xrefs:
                ref_type = xref.get('ref-type')
                rid = xref.get('rid')
                
                if not rid:
                    continue
                
                # Clean rid for comparison (remove spaces if any)
                clean_rid = rid.replace(' ', '')
                
                if ref_type == 'fig':
                    if clean_rid not in all_fig_ids:
                        issues.append({
                            'type': 'missing_figure_ref',
                            'severity': 'error',
                            'message': f'Figure reference "{rid}" not found',
                            'element': 'xref',
                            'id': rid,
                            'suggestion': f'Ensure there is a <fig id="{clean_rid}"> element'
                        })
                
                elif ref_type == 'table':
                    if clean_rid not in all_table_ids:
                        issues.append({
                            'type': 'missing_table_ref',
                            'severity': 'error',
                            'message': f'Table reference "{rid}" not found',
                            'element': 'xref',
                            'id': rid,
                            'suggestion': f'Ensure there is a <table-wrap id="{clean_rid}"> element'
                        })
                
                elif ref_type == 'bibr':
                    # For bibr references, we don't validate existence as they typically point to bibliography
                    # But we can check format
                    pass
                    
                elif ref_type == 'sec':
                    if clean_rid not in all_sec_ids:
                        issues.append({
                            'type': 'missing_section_ref',
                            'severity': 'error',
                            'message': f'Section reference "{rid}" not found',
                            'element': 'xref',
                            'id': rid,
                            'suggestion': f'Ensure there is a <sec id="{clean_rid}"> element'
                        })
        
        except Exception as e:
            issues.append({
                'type': 'reference_error',
                'severity': 'warning',
                'message': f'Error checking references: {str(e)}'
            })
        
        return issues
    
    def _validate_naming_consistency(self, root, filename):
        """Validate naming consistency in graphics."""
        issues = []
        
        if not filename:
            return issues
        
        try:
            # Extract pattern from filename
            base_name = filename.replace('.xml', '')
            pattern_match = re.match(r'([A-Za-z]+-\d+-\d+-\d+)', base_name)
            if not pattern_match:
                return issues
            
            expected_pattern = pattern_match.group(1)
            
            # Check all graphics
            graphics = root.findall('.//graphic')
            for graphic in graphics:
                # Try to get xlink:href with namespace
                href = graphic.get('{http://www.w3.org/1999/xlink}href', '')
                if not href:
                    # Try without namespace
                    href = graphic.get('href', '')
                
                if href:
                    img_filename = href.split('/')[-1] if '/' in href else href
                    base_img = img_filename.split('.')[0]
                    
                    # Check if filename matches expected pattern
                    if not base_img.startswith(expected_pattern):
                        issues.append({
                            'type': 'naming_inconsistency',
                            'severity': 'warning',
                            'message': f'Image filename "{img_filename}" does not match expected pattern',
                            'element': 'graphic',
                            'expected': expected_pattern,
                            'actual': base_img
                        })
        except Exception as e:
            issues.append({
                'type': 'naming_error',
                'severity': 'warning',
                'message': f'Error checking naming consistency: {str(e)}'
            })
        
        return issues
    
    def _validate_hierarchy(self, root):
        """Validate body hierarchy and structure."""
        issues = []
        
        try:
            # Check that sections are properly nested
            sections = root.findall('.//sec')
            for sec in sections:
                parent = sec.getparent()
                if parent is not None and parent.tag not in ['body', 'sec']:
                    issues.append({
                        'type': 'invalid_section_parent',
                        'severity': 'error',
                        'message': f'<sec> found inside <{parent.tag}> instead of <body> or another <sec>',
                        'element': 'sec'
                    })
        except Exception as e:
            issues.append({
                'type': 'hierarchy_error',
                'severity': 'warning',
                'message': f'Error checking hierarchy: {str(e)}'
            })
        
        return issues
    
    def _generate_preserved_xml(self, root, original_content):
        """Generate XML while preserving original entities."""
        try:
            # Serialize the parsed XML
            xml_str = ET.tostring(root, encoding='unicode', pretty_print=True)
            
            # Extract body content from the serialized XML
            body_content = self._extract_from_wrapper(xml_str)
            
            # Common XML entities that might get decoded
            # We'll re-encode them
            entity_mapping = {
                '&': '&amp;',
                '‘': '&#x2018;',
                '’': '&#x2019;',
                '「': '&#x300C;',
                '」': '&#x300D;',
                '『': '&#x300E;',
                '』': '&#x300F;',
                '·': '&#xB7;',
                '…': '&#x2026;',
                '–': '&#x2013;',
                '—': '&#x2014;',
                '‹': '&#x2039;',
                '›': '&#x203A;',
                '«': '&#xAB;',
                '»': '&#xBB;',
                '„': '&#x201E;',
                '“': '&#x201C;',
                '”': '&#x201D;',
                '•': '&#x2022;',
                '†': '&#x2020;',
                '‡': '&#x2021;',
                '′': '&#x2032;',
                '″': '&#x2033;',
                '€': '&#x20AC;',
                '£': '&#xA3;',
                '¥': '&#xA5;',
                '©': '&#xA9;',
                '®': '&#xAE;',
                '™': '&#x2122;',
                '°': '&#xB0;',
                '±': '&#xB1;',
                '×': '&#xD7;',
                '÷': '&#xF7;',
                '¼': '&#xBC;',
                '½': '&#xBD;',
                '¾': '&#xBE;'
            }
            
            # Replace decoded entities with their XML entity equivalents
            for decoded, encoded in entity_mapping.items():
                body_content = body_content.replace(decoded, encoded)
            
            # For other Unicode characters, we need to be more careful
            # Only encode characters that are likely to have been entities
            import re
            
            # Pattern for Unicode characters that might have been entities
            # This includes various punctuation and special symbols
            unicode_pattern = re.compile(r'[\u2010-\u201F\u2020-\u202F\u2030-\u203F\u2040-\u204F\u2050-\u205F\u2060-\u206F\u2070-\u209F\u20A0-\u20CF\u2100-\u214F\u2150-\u218F\u2190-\u21FF\u2200-\u22FF\u2300-\u23FF\u2400-\u243F\u2440-\u245F\u2460-\u24FF\u2500-\u257F\u2580-\u259F\u25A0-\u25FF\u2600-\u26FF\u2700-\u27BF\u27C0-\u27EF\u27F0-\u27FF\u2800-\u28FF\u2900-\u297F\u2980-\u29FF\u2A00-\u2AFF\u2B00-\u2BFF\u3000-\u303F]')
            
            def encode_unicode(match):
                char = match.group(0)
                # Convert to hex entity
                return f'&#x{ord(char):X};'
            
            # Apply encoding to likely Unicode characters
            body_content = unicode_pattern.sub(encode_unicode, body_content)
            
            return body_content
            
        except Exception as e:
            # If something goes wrong, fall back to standard serialization
            print(f"Error in _generate_preserved_xml: {e}")
            xml_str = ET.tostring(root, encoding='unicode', pretty_print=True)
            return self._extract_from_wrapper(xml_str)
    
    def _extract_from_wrapper(self, xml_str):
        """Extract the original content from the wrapper."""
        try:
            # Remove the <root> wrapper
            if '<root>' in xml_str and '</root>' in xml_str:
                # Extract content between <root> and </root>
                start = xml_str.find('<root>') + 6
                end = xml_str.find('</root>')
                if start != -1 and end != -1:
                    xml_str = xml_str[start:end].strip()
            
            # Remove the <body> wrapper if it exists
            if '<body>' in xml_str and '</body>' in xml_str:
                # Extract content between <body> and </body>
                start = xml_str.find('<body>') + 6
                end = xml_str.find('</body>')
                if start != -1 and end != -1:
                    xml_str = xml_str[start:end].strip()
            elif '<body ' in xml_str and '</body>' in xml_str:
                # Handle body tag with attributes
                body_start = xml_str.find('<body ')
                if body_start != -1:
                    start = xml_str.find('>', body_start) + 1
                    end = xml_str.find('</body>')
                    if start != -1 and end != -1:
                        xml_str = xml_str[start:end].strip()
            
            return xml_str
        except Exception as e:
            print(f"Error in _extract_from_wrapper: {e}")
            return xml_str


def display_issues(issues):
    """Display validation issues in a structured way."""
    if not issues:
        st.markdown('<div class="success-box">✅ No validation issues found!</div>', unsafe_allow_html=True)
        return
    
    # Group issues by severity
    error_issues = [i for i in issues if i.get('severity') == 'error']
    warning_issues = [i for i in issues if i.get('severity') == 'warning']
    
    # Display parse errors first with enhanced highlighting
    parse_issues = [i for i in issues if i.get('type') == 'parse_error']
    if parse_issues:
        with st.expander(f"🔴 Parse Errors ({len(parse_issues)})", expanded=True):
            for issue in parse_issues:
                display_enhanced_error(issue)
    
    # Display invalid tag issues next (they're critical per PMC requirements)
    invalid_tag_issues = [i for i in issues if i.get('type') == 'invalid_tag']
    if invalid_tag_issues:
        with st.expander(f"❌ Invalid Tag Errors ({len(invalid_tag_issues)})", expanded=True):
            for issue in invalid_tag_issues:
                display_invalid_tag_issue(issue)
    
    # Display namespace issues next (they're critical)
    namespace_issues = [i for i in issues if 'namespace' in i.get('type', '')]
    if namespace_issues:
        with st.expander(f"🔧 Namespace Issues ({len(namespace_issues)})", expanded=True):
            for issue in namespace_issues:
                display_namespace_issue(issue)
    
    # Display xref issues next (important for references)
    xref_issues = [i for i in issues if 'xref' in i.get('type', '') or 'ref' in i.get('type', '')]
    if xref_issues:
        with st.expander(f"🔗 Reference Issues ({len(xref_issues)})", expanded=True):
            for issue in xref_issues:
                display_issue_card(issue)
    
    # Display other errors
    other_errors = [i for i in error_issues if i.get('type') not in ['parse_error', 'invalid_tag'] and 'namespace' not in i.get('type', '') and 'xref' not in i.get('type', '') and 'ref' not in i.get('type', '')]
    if other_errors:
        with st.expander(f"❌ Other Errors ({len(other_errors)})", expanded=True):
            for issue in other_errors:
                display_issue_card(issue)
    
    # Display warnings
    if warning_issues:
        other_warnings = [i for i in warning_issues if 'namespace' not in i.get('type', '') and 'xref' not in i.get('type', '') and 'ref' not in i.get('type', '')]
        if other_warnings:
            with st.expander(f"⚠️ Other Warnings ({len(other_warnings)})", expanded=False):
                for issue in other_warnings:
                    display_issue_card(issue)


def display_enhanced_error(issue):
    """Display an enhanced error with exact location highlighting."""
    st.markdown(f"""
    <div class="error-box">
        <span class="type-badge tag-badge">🔴 PARSE ERROR</span>
        <strong style="color: #DC2626; font-size: 1.2rem;">{issue.get('message', 'XML Parse Error')}</strong>
    """, unsafe_allow_html=True)
    
    if 'line' in issue and issue['line'] > 0:
        st.caption(f"Line {issue['line']}, Column {issue.get('column', 'unknown')}")
    
    if 'problematic_tag' in issue and issue['problematic_tag']:
        st.markdown(f"**🔍 Problematic tag found:**")
        st.code(issue['problematic_tag'], language='xml')
    
    if 'highlighted_error' in issue:
        st.markdown("**🔍 Exact Error Location:**")
        st.code(issue['highlighted_error'], language='text')
    elif 'context' in issue:
        st.markdown("**Context:**")
        st.code(issue['context'], language='xml')
    
    if 'suggestion' in issue:
        st.markdown(f"""
        <div class="error-solution">
            <strong>💡 Solution:</strong> {issue['suggestion']}
        </div>
        """, unsafe_allow_html=True)
    
    # Common fixes for xref issues
    if 'xref' in issue.get('message', '').lower() or 'xref' in issue.get('suggestion', '').lower() or (issue.get('problematic_tag') and 'xref' in issue.get('problematic_tag', '')):
        st.markdown("""
        **✅ Correct xref syntax examples:**
        ```xml
        <!-- Single reference -->
        <xref ref-type="bibr" rid="b6">6</xref>
        
        <!-- Multiple references -->
        <xref ref-type="bibr" rid="b6 b7 b8">6-8</xref>
        
        <!-- With space in text only (not in rid!) -->
        <xref ref-type="bibr" rid="b6"> reference 6</xref>
        ```
        
        **❌ Common mistakes to avoid:**
        - `<xref ref-type="bibr" rid="b6">6<xref>` (missing / in closing tag)
        - `<xref ref-type="bibr" rid="b 6">6</xref>` (space in rid attribute)
        - `<xref ref-type="bibr" rid="b6">6</xref` (missing > in closing tag)
        """)
    
    st.markdown("</div>", unsafe_allow_html=True)


def display_invalid_tag_issue(issue):
    """Display an invalid tag issue prominently."""
    st.markdown(f"""
    <div class="error-box">
        <span class="type-badge tag-badge">🏷️ INVALID TAG</span>
        <strong style="color: #DC2626; font-size: 1.2rem;">{issue.get('message', 'Invalid tag found')}</strong>
    """, unsafe_allow_html=True)
    
    # Display the invalid tag name prominently
    tag_name = issue.get('element', 'unknown')
    st.markdown(f'<div class="invalid-tag-name">&lt;{tag_name}&gt;</div>', unsafe_allow_html=True)
    
    if 'line' in issue and issue['line'] > 0:
        st.caption(f"Line {issue['line']}")
    
    if 'context' in issue:
        st.markdown("**Problematic code:**")
        st.code(issue['context'], language='xml')
    
    if 'suggestion' in issue:
        st.info(f"💡 **Solution**: {issue['suggestion']}")
    
    # Show core PMC inline tags that are most commonly used
    core_tags_display = ', '.join([f"&lt;{tag}&gt;" for tag in ['sub', 'sup', 'italic', 'bold', 'underline', 'overline']])
    st.markdown(f"""
    **✅ Core PMC Inline Tags:**
    {core_tags_display}
    
    **Note:** PMC also allows many structural tags like &lt;sec&gt;, &lt;p&gt;, &lt;table&gt;, &lt;fig&gt;, &lt;xref&gt;, etc. 
    The tag you're using may be valid but needs to be checked against the complete PMC tag set.
    """)
    
    st.markdown("</div>", unsafe_allow_html=True)


def display_namespace_issue(issue):
    """Display a namespace issue with detailed help."""
    st.markdown(f"""
    <div class="namespace-box">
        <span class="type-badge namespace-badge">NAMESPACE</span>
        <strong>{issue.get('message', 'Namespace issue')}</strong>
    """, unsafe_allow_html=True)
    
    if 'line' in issue and 'column' in issue:
        st.caption(f"Line {issue['line']}, Column {issue['column']}")
    
    if 'context' in issue:
        st.markdown("**Problematic code:**")
        st.code(issue['context'], language='xml')
    
    if 'suggestion' in issue:
        st.info(f"💡 **Solution**: {issue['suggestion']}")
    
    # Add namespace help
    st.markdown("""
    **JATS Namespace Declarations:**
    ```xml
    <article xmlns:xlink="http://www.w3.org/1999/xlink"
             xmlns:mml="http://www.w3.org/1998/Math/MathML">
        <!-- Your content here -->
    </article>
    ```
    
    **For body-only validation**, add these to your XML:
    ```xml
    <body xmlns:xlink="http://www.w3.org/1999/xlink"
          xmlns:mml="http://www.w3.org/1998/Math/MathML">
        <!-- Body content -->
    </body>
    ```
    """)
    
    st.markdown("</div>", unsafe_allow_html=True)


def display_issue_card(issue):
    """Display a single issue card."""
    severity_color = {
        'error': 'error-box',
        'warning': 'warning-box'
    }.get(issue.get('severity', 'warning'), 'warning-box')
    
    # Determine badge type based on issue type
    issue_type = issue.get('type', '')
    if 'xref' in issue_type or 'ref' in issue_type:
        badge_type = 'xref-badge'
        badge_prefix = '🔗'
    elif 'mathml' in issue_type:
        badge_type = 'mathml-badge'
        badge_prefix = '🧮'
    elif 'namespace' in issue_type:
        badge_type = 'namespace-badge'
        badge_prefix = '🔧'
    elif 'table' in issue_type:
        badge_type = 'table-badge'
        badge_prefix = '📊'
    elif 'figure' in issue_type:
        badge_type = 'figure-badge'
        badge_prefix = '🖼️'
    elif 'tag' in issue_type:
        badge_type = 'tag-badge'
        badge_prefix = '🏷️'
    else:
        badge_type = 'tag-badge'
        badge_prefix = '🏷️'
    
    badge_text = issue_type.replace('_', ' ').title()
    
    st.markdown(f"""
    <div class="{severity_color}">
        <span class="type-badge {badge_type}">{badge_prefix} {badge_text}</span>
        <strong>{issue.get('message', 'No message')}</strong>
    """, unsafe_allow_html=True)
    
    # Additional details
    details = []
    if 'element' in issue:
        details.append(f"Element: {issue['element']}")
    if 'id' in issue:
        details.append(f"ID: {issue['id']}")
    if 'rid' in issue:
        details.append(f"rid: {issue['rid']}")
    if 'ref_type' in issue:
        details.append(f"ref-type: {issue['ref_type']}")
    if 'line' in issue and issue['line'] > 0:
        details.append(f"Line: {issue['line']}")
    if 'column' in issue:
        details.append(f"Column: {issue['column']}")
    
    if details:
        st.caption(" | ".join(details))
    
    if 'context' in issue:
        st.markdown("**Context:**")
        st.code(issue['context'], language='xml')
    
    if 'suggestion' in issue:
        st.info(f"💡 **Suggestion**: {issue['suggestion']}")
    
    if 'expected' in issue:
        expected = issue['expected']
        if isinstance(expected, list):
            expected = ', '.join(str(e) for e in expected[:5]) + ('...' if len(expected) > 5 else '')
        st.info(f"📋 **Expected**: {expected}")
    
    st.markdown("</div>", unsafe_allow_html=True)


def extract_body_content(xml_content):
    """Extract body content from full XML with namespace handling."""
    try:
        if not xml_content or not isinstance(xml_content, str):
            return ""
            
        # Check if it's already body content
        if '<body>' in xml_content or '<body ' in xml_content:
            return xml_content
        
        # Try to find body in full XML
        body_start = xml_content.find('<body>')
        if body_start == -1:
            body_start = xml_content.find('<body ')
        
        if body_start != -1:
            # Find the end of opening tag
            tag_end = xml_content.find('>', body_start)
            # Find closing body tag
            body_end = xml_content.find('</body>', body_start)
            
            if body_end != -1 and tag_end != -1:
                body_content = xml_content[tag_end + 1:body_end]
                return body_content.strip()
        
        return xml_content.strip()  # Return as-is if body not found
    except:
        return xml_content if xml_content else ""


# ============================================================================
# REPORT GENERATION FUNCTIONS
# ============================================================================

def generate_txt_report(result, filename="validation_report"):
    """Generate a TXT format validation report."""
    report_lines = []
    
    # Header
    report_lines.append("=" * 80)
    report_lines.append("PMC JATS BODY VALIDATION REPORT")
    report_lines.append("=" * 80)
    report_lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    report_lines.append(f"Filename: {result.get('filename', 'Unknown')}")
    report_lines.append("=" * 80)
    
    # Summary
    report_lines.append("\nSUMMARY")
    report_lines.append("-" * 40)
    report_lines.append(f"Validation Status: {'PASSED' if result['success'] else 'FAILED'}")
    
    issues = result.get('issues', [])
    error_count = len([i for i in issues if i.get('severity') == 'error'])
    warning_count = len([i for i in issues if i.get('severity') == 'warning'])
    
    report_lines.append(f"Total Issues: {len(issues)}")
    report_lines.append(f"  ├─ Errors: {error_count}")
    report_lines.append(f"  └─ Warnings: {warning_count}")
    
    # Content Statistics
    report_lines.append("\nCONTENT STATISTICS")
    report_lines.append("-" * 40)
    report_lines.append(f"Sections Found: {result.get('sections_found', 0)}")
    report_lines.append(f"Tables Found: {result.get('tables_found', 0)}")
    report_lines.append(f"Figures Found: {result.get('figures_found', 0)}")
    report_lines.append(f"MathML Elements: {result.get('mathml_elements', 0)}")
    
    # Issues by Category
    if issues:
        report_lines.append("\nISSUES BY CATEGORY")
        report_lines.append("-" * 40)
        
        # Count issues by type
        issue_types = {}
        for issue in issues:
            issue_type = issue.get('type', 'unknown')
            if issue_type not in issue_types:
                issue_types[issue_type] = 0
            issue_types[issue_type] += 1
        
        for issue_type, count in sorted(issue_types.items(), key=lambda x: x[1], reverse=True):
            report_lines.append(f"  {issue_type}: {count}")
    
    # Detailed Issues
    if issues:
        report_lines.append("\n" + "=" * 80)
        report_lines.append("DETAILED ISSUES")
        report_lines.append("=" * 80)
        
        # Group by severity
        for severity in ['error', 'warning']:
            severity_issues = [i for i in issues if i.get('severity') == severity]
            
            if severity_issues:
                report_lines.append(f"\n{severity.upper()}S ({len(severity_issues)})")
                report_lines.append("-" * 40)
                
                for i, issue in enumerate(severity_issues, 1):
                    report_lines.append(f"\n[{i}] {issue.get('message', 'No message')}")
                    
                    # Type badge
                    report_lines.append(f"    Type: {issue.get('type', 'unknown')}")
                    
                    # Element info
                    if 'element' in issue:
                        report_lines.append(f"    Element: {issue['element']}")
                    if 'id' in issue:
                        report_lines.append(f"    ID: {issue['id']}")
                    if 'rid' in issue:
                        report_lines.append(f"    rid: {issue['rid']}")
                    if 'ref_type' in issue:
                        report_lines.append(f"    ref-type: {issue['ref_type']}")
                    
                    # Location
                    location_parts = []
                    if 'line' in issue and issue['line'] > 0:
                        location_parts.append(f"Line: {issue['line']}")
                    if 'column' in issue:
                        location_parts.append(f"Column: {issue['column']}")
                    if location_parts:
                        report_lines.append(f"    Location: {', '.join(location_parts)}")
                    
                    # Context
                    if 'context' in issue:
                        # Clean context for text file (remove extra spaces, limit length)
                        context = issue['context'].strip()
                        if len(context) > 100:
                            context = context[:100] + "..."
                        report_lines.append(f"    Context: {context}")
                    
                    # Problematic tag
                    if 'problematic_tag' in issue and issue['problematic_tag']:
                        report_lines.append(f"    Problematic: {issue['problematic_tag']}")
                    
                    # Suggestion
                    if 'suggestion' in issue:
                        report_lines.append(f"    Suggestion: {issue['suggestion']}")
                    
                    # Expected values
                    if 'expected' in issue:
                        expected = issue['expected']
                        if isinstance(expected, list):
                            expected = ', '.join(str(e) for e in expected[:10])
                            if len(issue['expected']) > 10:
                                expected += f" ... and {len(issue['expected']) - 10} more"
                        report_lines.append(f"    Expected: {expected}")
    
    # Footer
    report_lines.append("\n" + "=" * 80)
    report_lines.append("END OF REPORT")
    report_lines.append("=" * 80)
    
    return "\n".join(report_lines)


def generate_html_report(result, filename="validation_report"):
    """Generate an HTML format validation report."""
    
    # Determine overall status
    issues = result.get('issues', [])
    error_count = len([i for i in issues if i.get('severity') == 'error'])
    warning_count = len([i for i in issues if i.get('severity') == 'warning'])
    
    # Count issues by type
    issue_types = {}
    for issue in issues:
        issue_type = issue.get('type', 'unknown')
        if issue_type not in issue_types:
            issue_types[issue_type] = 0
        issue_types[issue_type] += 1
    
    # Generate issue rows HTML
    issue_rows_html = ""
    for i, issue in enumerate(issues, 1):
        severity_class = "error-item" if issue.get('severity') == 'error' else "warning-item"
        severity_badge = "🔴 ERROR" if issue.get('severity') == 'error' else "🟡 WARNING"
        
        # Determine icon based on issue type
        issue_type = issue.get('type', '')
        if 'xref' in issue_type or 'ref' in issue_type:
            icon = "🔗"
        elif 'mathml' in issue_type:
            icon = "🧮"
        elif 'namespace' in issue_type:
            icon = "🔧"
        elif 'table' in issue_type:
            icon = "📊"
        elif 'figure' in issue_type:
            icon = "🖼️"
        elif 'tag' in issue_type:
            icon = "🏷️"
        else:
            icon = "📝"
        
        # Build details HTML
        details_html = ""
        if 'element' in issue:
            details_html += f'<span class="detail-tag">Element: {issue["element"]}</span>'
        if 'id' in issue:
            details_html += f'<span class="detail-tag">ID: {issue["id"]}</span>'
        if 'rid' in issue:
            details_html += f'<span class="detail-tag">rid: {issue["rid"]}</span>'
        if 'ref_type' in issue:
            details_html += f'<span class="detail-tag">ref-type: {issue["ref_type"]}</span>'
        if 'line' in issue and issue['line'] > 0:
            details_html += f'<span class="detail-tag">Line: {issue["line"]}</span>'
        if 'column' in issue:
            details_html += f'<span class="detail-tag">Column: {issue["column"]}</span>'
        
        # Context HTML
        context_html = ""
        if 'context' in issue:
            context_html = f'<div class="context-box"><pre><code>{issue["context"].strip()}</code></pre></div>'
        
        # Highlighted error HTML (for parse errors)
        highlighted_html = ""
        if 'highlighted_error' in issue:
            highlighted_html = f'<div class="context-box"><pre><code>{issue["highlighted_error"]}</code></pre></div>'
        
        # Problematic tag HTML
        problematic_html = ""
        if 'problematic_tag' in issue and issue['problematic_tag']:
            problematic_html = f'<div class="context-box"><strong>🔍 Problematic tag:</strong><pre><code>{issue["problematic_tag"]}</code></pre></div>'
        
        # Suggestion HTML
        suggestion_html = ""
        if 'suggestion' in issue:
            suggestion_html = f'<div class="suggestion">💡 <strong>Suggestion:</strong> {issue["suggestion"]}</div>'
        
        issue_rows_html += f"""
        <div class="issue-item {severity_class}">
            <div class="issue-header">
                <span class="severity-badge">{severity_badge}</span>
                <span class="issue-type">{icon} {issue.get('type', 'unknown').replace('_', ' ').title()}</span>
            </div>
            <div class="issue-message">{issue.get('message', 'No message')}</div>
            <div class="issue-details">{details_html}</div>
            {problematic_html}
            {highlighted_html}
            {context_html}
            {suggestion_html}
        </div>
        """
    
    # Generate issue types HTML
    issue_types_html = ""
    for issue_type, count in sorted(issue_types.items(), key=lambda x: x[1], reverse=True):
        issue_types_html += f'<div class="stat-item"><span class="stat-label">{issue_type.replace("_", " ").title()}:</span> <span class="stat-value">{count}</span></div>'
    
    # Build the complete HTML report
    html_report = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>PMC JATS Body Validation Report</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
            line-height: 1.6;
            color: #333;
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f5f5f5;
        }}
        .report-container {{
            background-color: white;
            border-radius: 10px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
            padding: 30px;
        }}
        .header {{
            text-align: center;
            margin-bottom: 30px;
            padding-bottom: 20px;
            border-bottom: 3px solid #1E3A8A;
        }}
        .header h1 {{
            color: #1E3A8A;
            margin: 0;
            font-size: 2rem;
        }}
        .header .subtitle {{
            color: #6B7280;
            margin-top: 10px;
            font-size: 1rem;
        }}
        .status-banner {{
            padding: 20px;
            border-radius: 8px;
            margin-bottom: 30px;
            text-align: center;
            font-size: 1.5rem;
            font-weight: bold;
        }}
        .status-passed {{
            background-color: #D1FAE5;
            color: #065F46;
            border: 2px solid #10B981;
        }}
        .status-failed {{
            background-color: #FEE2E2;
            color: #991B1B;
            border: 2px solid #DC2626;
        }}
        .stats-grid {{
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 20px;
            margin-bottom: 30px;
        }}
        .stat-card {{
            background-color: #F9FAFB;
            padding: 20px;
            border-radius: 8px;
            text-align: center;
            border: 1px solid #E5E7EB;
        }}
        .stat-card h3 {{
            margin: 0;
            font-size: 2rem;
            color: #1E3A8A;
        }}
        .stat-card p {{
            margin: 5px 0 0;
            color: #6B7280;
            font-size: 0.9rem;
        }}
        .section-title {{
            font-size: 1.3rem;
            color: #1E3A8A;
            margin: 20px 0 10px;
            padding-bottom: 5px;
            border-bottom: 2px solid #E5E7EB;
        }}
        .issue-item {{
            padding: 15px;
            margin: 10px 0;
            border-radius: 6px;
            border-left: 4px solid;
        }}
        .error-item {{
            background-color: #FEF2F2;
            border-left-color: #DC2626;
        }}
        .warning-item {{
            background-color: #FFFBEB;
            border-left-color: #F59E0B;
        }}
        .issue-header {{
            display: flex;
            align-items: center;
            gap: 10px;
            margin-bottom: 8px;
        }}
        .severity-badge {{
            padding: 3px 8px;
            border-radius: 12px;
            font-size: 0.8rem;
            font-weight: 600;
        }}
        .error-item .severity-badge {{
            background-color: #DC2626;
            color: white;
        }}
        .warning-item .severity-badge {{
            background-color: #F59E0B;
            color: white;
        }}
        .issue-type {{
            font-size: 0.9rem;
            color: #6B7280;
        }}
        .issue-message {{
            font-weight: 600;
            margin: 5px 0;
        }}
        .issue-details {{
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
            margin: 5px 0;
        }}
        .detail-tag {{
            background-color: #E5E7EB;
            padding: 2px 8px;
            border-radius: 12px;
            font-size: 0.8rem;
            color: #374151;
        }}
        .context-box {{
            background-color: #1F2937;
            color: #E5E7EB;
            padding: 10px;
            border-radius: 4px;
            margin: 8px 0;
            font-family: 'Courier New', monospace;
            font-size: 0.9rem;
            overflow-x: auto;
            white-space: pre-wrap;
        }}
        .context-box pre {{
            margin: 0;
            color: #E5E7EB;
            white-space: pre-wrap;
            word-wrap: break-word;
        }}
        .suggestion {{
            background-color: #E0F2FE;
            padding: 8px 12px;
            border-radius: 4px;
            margin: 8px 0;
            color: #0369A1;
        }}
        .summary-stats {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
            margin-bottom: 30px;
        }}
        .summary-box {{
            background-color: #F9FAFB;
            padding: 20px;
            border-radius: 8px;
        }}
        .summary-box h3 {{
            margin-top: 0;
            color: #1E3A8A;
        }}
        .stat-list {{
            margin: 10px 0;
        }}
        .stat-item {{
            display: flex;
            justify-content: space-between;
            padding: 5px 0;
            border-bottom: 1px dashed #E5E7EB;
        }}
        .stat-label {{
            color: #4B5563;
        }}
        .stat-value {{
            font-weight: 600;
            color: #1E3A8A;
        }}
        .footer {{
            margin-top: 30px;
            padding-top: 20px;
            border-top: 2px solid #E5E7EB;
            text-align: center;
            color: #6B7280;
            font-size: 0.9rem;
        }}
    </style>
</head>
<body>
    <div class="report-container">
        <div class="header">
            <h1>🔬 PMC JATS Body Validation Report</h1>
            <div class="subtitle">Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</div>
            <div class="subtitle">Filename: {result.get('filename', 'Unknown')}</div>
        </div>
        
        <div class="status-banner {'status-passed' if result['success'] else 'status-failed'}">
            {'✅ VALIDATION PASSED' if result['success'] else '❌ VALIDATION FAILED'}
        </div>
        
        <div class="stats-grid">
            <div class="stat-card">
                <h3>{result.get('sections_found', 0)}</h3>
                <p>Sections Found</p>
            </div>
            <div class="stat-card">
                <h3>{result.get('tables_found', 0)}</h3>
                <p>Tables Found</p>
            </div>
            <div class="stat-card">
                <h3>{result.get('figures_found', 0)}</h3>
                <p>Figures Found</p>
            </div>
            <div class="stat-card">
                <h3>{result.get('mathml_elements', 0)}</h3>
                <p>MathML Elements</p>
            </div>
        </div>
        
        <div class="summary-stats">
            <div class="summary-box">
                <h3>📊 Issue Summary</h3>
                <div class="stat-item">
                    <span class="stat-label">Total Issues:</span>
                    <span class="stat-value">{len(issues)}</span>
                </div>
                <div class="stat-item">
                    <span class="stat-label">Errors:</span>
                    <span class="stat-value" style="color: #DC2626;">{error_count}</span>
                </div>
                <div class="stat-item">
                    <span class="stat-label">Warnings:</span>
                    <span class="stat-value" style="color: #F59E0B;">{warning_count}</span>
                </div>
            </div>
            <div class="summary-box">
                <h3>📋 Issues by Category</h3>
                {issue_types_html}
            </div>
        </div>
        
        <h2 class="section-title">🔍 Detailed Issues</h2>
        
        {issue_rows_html if issue_rows_html else '<div class="success-box" style="background-color: #D1FAE5; padding: 20px; border-radius: 8px; text-align: center;">✅ No issues found in the validation.</div>'}
        
        <div class="footer">
            <p>PMC JATS Body Validator | Generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </div>
    </div>
</body>
</html>
"""
    
    return html_report


def main():
    st.markdown('<h1 class="main-header">🔬 PMC JATS Body Validator</h1>', unsafe_allow_html=True)
    st.markdown('<p style="text-align: center; color: #6B7280; font-size: 1.1rem;">Validate JATS XML body section according to PMC standards</p>', unsafe_allow_html=True)
    
    # Sidebar with check options
    with st.sidebar:
        st.header("⚙️ Validation Checks")
        
        st.subheader("🔤 Tag Validation")
        st.markdown("**PMC Core Inline Tags:** `<sub>`, `<sup>`, `<italic>`, `<bold>`, `<underline>`, `<overline>`")
        st.markdown("*Note: PMC also allows many structural tags like `<sec>`, `<p>`, `<table>`, `<fig>`, `<xref>*, etc.*")
        check_invalid_tags = st.checkbox("Validate against PMC allowed tags", value=True, 
                                       help="Check for any tags not in the allowed PMC list")
        check_mathml = st.checkbox("MathML validation (mml:mtext warnings)", value=True)
        auto_fix_mathml = st.checkbox("Auto-fix consecutive mml:mtext", value=False, 
                                     help="Automatically merge consecutive mml:mtext elements")
        check_xref = st.checkbox("XRef validation (rid attributes)", value=True)
        auto_fix_xref = st.checkbox("Auto-fix xref rid spaces", value=True,
                                   help="Automatically remove spaces from xref rid attributes")
        preserve_entities = st.checkbox("Preserve XML entities", value=True,
                                       help="Keep &#x...; entities instead of converting to Unicode characters")
        check_inline_tags = st.checkbox("Inline tags (italic, bold, sup, sub)", value=True)
        check_table_tags = st.checkbox("Table tags (td, th, tr)", value=True)
        check_paragraphs = st.checkbox("Paragraph and title tags", value=True)
        
        st.subheader("🏗️ Structure Validation")
        check_sections = st.checkbox("Section structure and sec-type", value=True)
        check_hierarchy = st.checkbox("Body hierarchy", value=True)
        check_references = st.checkbox("Figure/table references", value=True)
        
        st.subheader("📝 Content Validation")
        check_special_chars = st.checkbox("Special characters", value=True)
        check_tag_matching = st.checkbox("Tag opening/closing", value=True)
        check_naming = st.checkbox("Naming consistency", value=True)
        
        st.divider()
        
        # Namespace fix option
        st.subheader("🔧 Namespace Handling")
        auto_fix_namespaces = st.checkbox("Auto-add missing namespace declarations", value=True)
        
        st.divider()
        
        # File upload
        st.subheader("📤 Upload XML File")
        uploaded_file = st.file_uploader(
            "Choose JATS XML file",
            type=['xml'],
            help="Upload JATS XML file for body validation"
        )
    
    # Main content
    if uploaded_file is not None:
        # Read and process file
        try:
            xml_content = uploaded_file.read().decode('utf-8')
            filename = uploaded_file.name
            
            # Create tabs
            tab1, tab2, tab3, tab4, tab5 = st.tabs(["Validation Results", "XML Content", "Quick Fix", "Fixed XML", "Reports"])
            
            with tab1:
                # Initialize validator
                validator = JATSBodyValidator()
                
                # Store original content for reference
                original_xml_content = xml_content
                
                # Auto-fix namespace issue if requested
                if auto_fix_namespaces and 'xmlns:xlink' not in xml_content:
                    # Add namespace declarations to body
                    if '<body>' in xml_content:
                        xml_content = xml_content.replace('<body>', '<body xmlns:xlink="http://www.w3.org/1999/xlink" xmlns:mml="http://www.w3.org/1998/Math/MathML">')
                    elif '<body ' in xml_content:
                        # Insert namespaces into existing body tag
                        xml_content = re.sub(r'<body\s+', '<body xmlns:xlink="http://www.w3.org/1999/xlink" xmlns:mml="http://www.w3.org/1998/Math/MathML" ', xml_content)
                
                # Validate with optional auto-fix options
                with st.spinner(f"Validating {filename}..."):
                    result = validator.validate_body_structure(
                        xml_content, 
                        filename=filename, 
                        auto_fix_mathml=auto_fix_mathml,
                        auto_fix_xref=auto_fix_xref,
                        preserve_entities=preserve_entities
                    )
                
                # Store result in session state for report generation
                st.session_state['validation_result'] = result
                
                # Display validation summary
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    st.metric("Sections", result.get('sections_found', 0))
                with col2:
                    st.metric("Tables", result.get('tables_found', 0))
                with col3:
                    st.metric("Figures", result.get('figures_found', 0))
                with col4:
                    st.metric("MathML", result.get('mathml_elements', 0))
                
                # Display validation status
                if result['success']:
                    st.markdown('<div class="success-box">✅ Validation successful! All checks passed.</div>', unsafe_allow_html=True)
                else:
                    error_count = len([i for i in result.get('issues', []) if i.get('severity') == 'error'])
                    warning_count = len([i for i in result.get('issues', []) if i.get('severity') == 'warning'])
                    
                    # Check specifically for invalid tags
                    invalid_tag_count = len([i for i in result.get('issues', []) if i.get('type') == 'invalid_tag'])
                    
                    if invalid_tag_count > 0:
                        st.markdown(f'<div class="error-box">❌ Validation failed with {invalid_tag_count} invalid tag error(s). Only PMC tags are allowed.</div>', unsafe_allow_html=True)
                    elif error_count > 0:
                        st.markdown(f'<div class="error-box">❌ Validation failed with {error_count} error(s) and {warning_count} warning(s)</div>', unsafe_allow_html=True)
                    else:
                        st.markdown(f'<div class="warning-box">⚠️ Validation passed with {warning_count} warning(s)</div>', unsafe_allow_html=True)
                
                # Display issues with enhanced error highlighting
                display_issues(result.get('issues', []))
            
            with tab2:
                # Display original XML content
                st.subheader("📄 Original XML Content")
                st.code(original_xml_content, language='xml', line_numbers=True)
                
                # Extract and display body only
                st.subheader("📋 Extracted Body Content")
                body_content = extract_body_content(original_xml_content)
                st.code(body_content, language='xml', line_numbers=True)
                
                # Download button for body content - check if content exists
                if body_content and body_content.strip():  # Check if content is not None or empty
                    st.download_button(
                        label="📥 Download Body Content",
                        data=body_content,
                        file_name="body_content.xml",
                        mime="application/xml"
                    )
                else:
                    st.warning("No body content extracted.")
            
            with tab3:
                st.subheader("🛠️ Quick Fix Suggestions")
                
                # Check for common issues and suggest fixes
                issues = result.get('issues', [])
                
                # Group issues by type for batch fixes
                invalid_tag_issues = [i for i in issues if i.get('type') == 'invalid_tag']
                namespace_issues = [i for i in issues if 'namespace' in i.get('type', '')]
                xref_issues = [i for i in issues if 'xref' in i.get('type', '') or 'ref' in i.get('type', '')]
                mathml_issues = [i for i in issues if 'mathml' in i.get('type', '')]
                tag_issues = [i for i in issues if 'mismatched' in i.get('type', '') or 'malformed' in i.get('type', '')]
                
                if not any([invalid_tag_issues, namespace_issues, xref_issues, mathml_issues, tag_issues]):
                    st.info("No common issues detected that can be automatically fixed.")
                
                else:
                    if invalid_tag_issues:
                        with st.expander("🏷️ Fix Invalid Tag Issues", expanded=True):
                            st.markdown("""
                            <div style="background-color: #FEE2E2; padding: 1rem; border-radius: 0.5rem; margin-bottom: 1rem;">
                                <strong style="color: #DC2626;">⚠️ Invalid tags detected!</strong>
                                <p>PMC allows a comprehensive set of tags including:</p>
                                <ul>
                                    <li><strong>Core inline tags:</strong> <code>&lt;sub&gt;</code>, <code>&lt;sup&gt;</code>, <code>&lt;italic&gt;</code>, <code>&lt;bold&gt;</code>, <code>&lt;underline&gt;</code>, <code>&lt;overline&gt;</code></li>
                                    <li><strong>Structural tags:</strong> <code>&lt;sec&gt;</code>, <code>&lt;p&gt;</code>, <code>&lt;title&gt;</code>, <code>&lt;list&gt;</code>, <code>&lt;fig&gt;</code>, <code>&lt;table&gt;</code></li>
                                    <li><strong>Reference tags:</strong> <code>&lt;xref&gt;</code>, <code>&lt;ext-link&gt;</code>, <code>&lt;uri&gt;</code>, <code>&lt;email&gt;</code></li>
                                    <li><strong>Table tags:</strong> <code>&lt;table&gt;</code>, <code>&lt;thead&gt;</code>, <code>&lt;tbody&gt;</code>, <code>&lt;tr&gt;</code>, <code>&lt;td&gt;</code>, <code>&lt;th&gt;</code>, <code>&lt;table-wrap-foot&gt;</code></li>
                                    <li><strong>MathML tags:</strong> <code>&lt;mml:math&gt;</code>, <code>&lt;mml:mrow&gt;</code>, <code>&lt;mml:mi&gt;</code>, etc.</li>
                                </ul>
                                <p>The tag you're using may be misspelled or not part of the PMC tag set.</p>
                            </div>
                            """, unsafe_allow_html=True)
                            
                            # Show examples of invalid tags
                            for issue in invalid_tag_issues[:5]:  # Show first 5
                                invalid_tag = issue.get('element', 'unknown')
                                st.markdown(f"""
                                <div style="background-color: #FEF3C7; padding: 0.5rem; border-radius: 0.25rem; margin: 0.5rem 0;">
                                    <strong>Invalid tag:</strong> <code>&lt;{invalid_tag}&gt;</code>
                                </div>
                                """, unsafe_allow_html=True)
                                if 'context' in issue:
                                    st.code(issue['context'], language='xml')
                            
                            st.warning("Invalid tags must be manually removed or replaced. Auto-fix is not available for invalid tags as they need to be properly handled based on context.")
                    
                    if namespace_issues:
                        with st.expander("🔧 Fix Namespace Issues", expanded=True):
                            st.write("**Problem**: Missing namespace declarations")
                            st.code("""Add these declarations to your <body> or root element:

<body xmlns:xlink="http://www.w3.org/1999/xlink"
      xmlns:mml="http://www.w3.org/1998/Math/MathML"
      xmlns:xml="http://www.w3.org/XML/1998/namespace">
    <!-- Your content here -->
</body>""", language='xml')
                            
                            # Auto-fix button
                            if st.button("Apply namespace fix", key="namespace_fix"):
                                fixed_xml = original_xml_content
                                if '<body>' in fixed_xml:
                                    fixed_xml = fixed_xml.replace('<body>', '<body xmlns:xlink="http://www.w3.org/1999/xlink" xmlns:mml="http://www.w3.org/1998/Math/MathML">')
                                elif '<body ' in fixed_xml:
                                    fixed_xml = re.sub(r'<body\s+', '<body xmlns:xlink="http://www.w3.org/1999/xlink" xmlns:mml="http://www.w3.org/1998/Math/MathML" ', fixed_xml)
                                
                                st.session_state['fixed_xml'] = fixed_xml
                                st.success("Namespace declarations added!")
                                st.rerun()
                    
                    if xref_issues:
                        with st.expander("🔗 Fix XRef Reference Issues", expanded=True):
                            st.write("**Problem**: Invalid xref rid attributes (spaces in IDs)")
                            
                            # Show examples
                            for issue in xref_issues[:3]:
                                if 'invalid_xref_rid' in issue.get('type', ''):
                                    old_rid = issue.get('rid', '')
                                    new_rid = old_rid.replace(' ', '')
                                    st.code(f"""
Before: <xref ref-type="{issue.get('ref_type', 'bibr')}" rid="{old_rid}"> {old_rid.split()[-1]}</xref>
After:  <xref ref-type="{issue.get('ref_type', 'bibr')}" rid="{new_rid}"> {new_rid.replace('b', '')}</xref>
""", language='xml')
                            
                            if auto_fix_xref:
                                st.info("Auto-fix for xref rid spaces is enabled and will be applied during validation.")
                            else:
                                if st.button("Apply xref rid fixes", key="xref_fix"):
                                    st.session_state['fixed_xml'] = re.sub(
                                        r'(<xref[^>]*rid=")([^"]*)\s+([^"]*)(")', 
                                        r'\1\2\3\4', 
                                        original_xml_content
                                    )
                                    st.success("XRef rid fixes applied! Check the Fixed XML tab.")
                                    st.rerun()
                    
                    if mathml_issues and auto_fix_mathml:
                        with st.expander("🧮 Fix MathML Issues", expanded=True):
                            st.write("**Problem**: Consecutive or empty mml:mtext elements")
                            st.info("MathML auto-fix was already applied during validation.")
                    
                    if tag_issues:
                        with st.expander("🏷️ Fix Tag Issues", expanded=True):
                            st.write("**Problem**: Mismatched opening/closing tags")
                            
                            # Show examples of fixes
                            for issue in tag_issues[:3]:  # Show first 3
                                if 'suggestion' in issue:
                                    st.code(f"""
Before: {issue.get('context', '')}
After:  {issue.get('context', '').replace(f"<{issue['element']}>", f"</{issue['element']}>")}
""", language='xml')
                            
                            # Bulk fix button - Updated to preserve entities
                            if st.button("Apply tag fixes", key="tag_fix"):
                                fixed_xml = original_xml_content
                                # Fix common tag patterns while preserving entities
                                tag_fixes = [
                                    (r'<italic>([^<]+)<italic>', r'<italic>\1</italic>'),
                                    (r'<bold>([^<]+)<bold>', r'<bold>\1</bold>'),
                                    (r'<sup>([^<]+)<sup>', r'<sup>\1</sup>'),
                                    (r'<sub>([^<]+)<sub>', r'<sub>\1</sub>'),
                                    (r'<underline>([^<]+)<underline>', r'<underline>\1</underline>'),
                                    (r'<overline>([^<]+)<overline>', r'<overline>\1</overline>'),
                                    (r'<p>([^<]+)<p>', r'<p>\1</p>'),
                                ]
                                
                                for pattern, replacement in tag_fixes:
                                    # Use a more careful replacement that preserves everything between tags
                                    def replace_preserve_entities(match):
                                        content = match.group(1)
                                        # Keep the content exactly as is (preserves entities)
                                        return replacement.replace(r'\1', content)
                                    
                                    fixed_xml = re.sub(pattern, replace_preserve_entities, fixed_xml, flags=re.IGNORECASE)
                                
                                st.session_state['fixed_xml'] = fixed_xml
                                st.success("Tag fixes applied!")
                                st.rerun()
            
            with tab4:
                # Display fixed XML if available
                st.subheader("📝 Fixed XML")
                
                if 'fixed_xml' in st.session_state and st.session_state['fixed_xml']:
                    fixed_content = st.session_state['fixed_xml']
                    if fixed_content and fixed_content.strip():
                        st.code(fixed_content, language='xml', line_numbers=True)
                        
                        # Show comparison with original
                        with st.expander("Compare with Original", expanded=False):
                            col1, col2 = st.columns(2)
                            with col1:
                                st.markdown("**Original**")
                                # Show a snippet of original
                                st.code(original_xml_content[:1000] + "..." if len(original_xml_content) > 1000 else original_xml_content, language='xml')
                            with col2:
                                st.markdown("**Fixed**")
                                # Show a snippet of fixed
                                st.code(fixed_content[:1000] + "..." if len(fixed_content) > 1000 else fixed_content, language='xml')
                        
                        # Download button for fixed XML - check if content exists
                        st.download_button(
                            label="📥 Download Fixed XML",
                            data=fixed_content,
                            file_name="fixed_" + filename,
                            mime="application/xml"
                        )
                        
                        # Validate the fixed version
                        if st.button("Validate Fixed XML", key="validate_fixed"):
                            with st.spinner("Validating fixed XML..."):
                                fixed_result = validator.validate_body_structure(
                                    fixed_content, 
                                    filename="fixed_" + filename,
                                    auto_fix_mathml=auto_fix_mathml,
                                    auto_fix_xref=auto_fix_xref,
                                    preserve_entities=preserve_entities
                                )
                            
                            if fixed_result['success']:
                                st.success("✅ Fixed XML validation successful!")
                            else:
                                error_count = len([i for i in fixed_result.get('issues', []) if i.get('severity') == 'error'])
                                st.error(f"❌ Fixed XML still has {error_count} error(s)")
                                
                                display_issues(fixed_result.get('issues', []))
                    else:
                        st.info("Fixed XML content is empty.")
                else:
                    if result.get('fixed_xml'):
                        # Use the auto-fixed XML from validation
                        fixed_xml_content = result['fixed_xml']
                        if fixed_xml_content and fixed_xml_content.strip():
                            st.code(fixed_xml_content, language='xml', line_numbers=True)
                            
                            # Show comparison with original
                            with st.expander("Compare with Original", expanded=False):
                                col1, col2 = st.columns(2)
                                with col1:
                                    st.markdown("**Original**")
                                    # Show a snippet of original
                                    st.code(original_xml_content[:1000] + "..." if len(original_xml_content) > 1000 else original_xml_content, language='xml')
                                with col2:
                                    st.markdown("**Auto-Fixed**")
                                    # Show a snippet of fixed
                                    st.code(fixed_xml_content[:1000] + "..." if len(fixed_xml_content) > 1000 else fixed_xml_content, language='xml')
                            
                            # Download button for auto-fixed XML
                            st.download_button(
                                label="📥 Download Auto-Fixed XML",
                                data=fixed_xml_content,
                                file_name="auto_fixed_" + filename,
                                mime="application/xml"
                            )
                        else:
                            st.info("Auto-fixed XML content is empty.")
                    else:
                        st.info("No fixes have been applied yet. Use the 'Quick Fix' tab to apply fixes.")
            
            with tab5:
                st.subheader("📊 Validation Reports")
                
                # Check if we have validation results
                if 'validation_result' in st.session_state:
                    result = st.session_state['validation_result']
                    
                    st.markdown("""
                    <div class="report-container">
                        <h3>Download Validation Reports</h3>
                        <p>Generate comprehensive validation reports in TXT or HTML format for documentation and sharing.</p>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        st.markdown("### 📄 TXT Report")
                        st.markdown("Plain text format suitable for email, documentation, or further processing.")
                        
                        # Generate TXT report
                        txt_report = generate_txt_report(result, filename)
                        
                        # Download button for TXT report
                        st.download_button(
                            label="📥 Download TXT Report",
                            data=txt_report,
                            file_name=f"{filename.replace('.xml', '')}_validation_report.txt",
                            mime="text/plain",
                            key="download_txt"
                        )
                        
                        # Preview TXT report
                        with st.expander("Preview TXT Report"):
                            st.text(txt_report[:2000] + ("..." if len(txt_report) > 2000 else ""))
                    
                    with col2:
                        st.markdown("### 🌐 HTML Report")
                        st.markdown("Rich HTML format with styling, suitable for sharing and presentation.")
                        
                        # Generate HTML report
                        html_report = generate_html_report(result, filename)
                        
                        # Download button for HTML report
                        st.download_button(
                            label="📥 Download HTML Report",
                            data=html_report,
                            file_name=f"{filename.replace('.xml', '')}_validation_report.html",
                            mime="text/html",
                            key="download_html"
                        )
                        
                        # Preview HTML report
                        with st.expander("Preview HTML Report"):
                            st.components.v1.html(html_report[:5000] + "...", height=400, scrolling=True)
                    
                    # Report statistics
                    st.markdown("### 📈 Report Statistics")
                    
                    issues = result.get('issues', [])
                    error_count = len([i for i in issues if i.get('severity') == 'error'])
                    warning_count = len([i for i in issues if i.get('severity') == 'warning'])
                    
                    col1, col2, col3, col4 = st.columns(4)
                    with col1:
                        st.metric("Total Issues", len(issues))
                    with col2:
                        st.metric("Errors", error_count, delta_color="inverse")
                    with col3:
                        st.metric("Warnings", warning_count)
                    with col4:
                        st.metric("Pass Rate", f"{100 - (error_count * 100 / max(len(issues), 1)):.1f}%" if issues else "100%")
                    
                    # Include fixed XML in report if available
                    if result.get('fixed_xml'):
                        st.info("✅ Fixed XML is available and will be referenced in the reports.")
                    
                else:
                    st.info("Please validate an XML file first to generate reports.")
        
        except Exception as e:
            st.error(f"Error processing file: {str(e)}")
            st.info("Please check if the uploaded file is a valid XML file.")
    
    else:
        # No file uploaded - show instructions
        st.markdown("""
        ## 📋 How to Use This Validator
        
        ### 1. **Upload Your XML File**
        - Use the uploader in the sidebar
        - Supports full JATS XML or body fragments
        
        ### 2. **Configure Validation Checks**
        - Select which checks to run in the sidebar
        - **Important**: Check "Preserve XML entities" to keep &#x...; encoding
        - Enable auto-fix for common issues
        
        ### 3. **Review Results**
        - **Validation Results**: See all issues found with exact error highlighting
        - **XML Content**: View original and extracted body
        - **Quick Fix**: Apply automated fixes
        - **Fixed XML**: Download corrected version
        - **Reports**: Generate TXT and HTML validation reports
        
        ### 4. **Generate Reports**
        After validation, go to the **Reports** tab to:
        - Download comprehensive TXT reports
        - Generate styled HTML reports
        - Share validation results with your team
        - Document validation findings
        
        ### 5. **Common JATS Issues Fixed**
        
        #### 🏷️ PMC Tag Validation
        **PMC allows a comprehensive set of tags including:**
        
        **Core inline tags:**
        - `<sub>` - Subscript
        - `<sup>` - Superscript  
        - `<italic>` - Italic text
        - `<bold>` - Bold text
        - `<underline>` - Underlined text
        - `<overline>` - Overlined text
        
        **Structural tags:**
        - `<sec>`, `<p>`, `<title>` - Sections and paragraphs
        - `<list>`, `<list-item>` - Lists
        - `<fig>`, `<table>`, `<table-wrap>` - Figures and tables
        - `<xref>`, `<ext-link>`, `<uri>` - References and links
        
        **Table tags:**
        - `<thead>`, `<tbody>`, `<tfoot>` - Table sections
        - `<tr>`, `<td>`, `<th>` - Table rows and cells
        - `<table-wrap-foot>` - Table footnotes (valid PMC tag!)
        
        **MathML tags:**
        - `<mml:math>`, `<mml:mrow>`, `<mml:mi>`, etc.
        
        Any tag not in the PMC tag set will be reported as an error with the exact tag name.
        
        Example of invalid tag:
        ```xml
        <!-- Before (INVALID) -->
        <overlin>This is overlined text</overlin>
        
        <!-- Error message: Invalid tag found: "overlin" is not allowed -->
        <!-- After (VALID) -->
        <overline>This is overlined text</overline>
        ```
        
        #### 🔧 Namespace Issues
        ```xml
        <!-- Before -->
        <body>
            <fig xlink:href="image.jpg">
        
        <!-- After -->
        <body xmlns:xlink="http://www.w3.org/1999/xlink">
            <fig xlink:href="image.jpg">
        ```
        
        #### 🏷️ Tag Matching
        ```xml
        <!-- Before -->
        <italic>text<italic>
        
        <!-- After -->
        <italic>text</italic>
        ```
        
        #### 🧮 MathML Issues
        ```xml
        <!-- Before -->
        <mml:mtext>A</mml:mtext><mml:mtext>B</mml:mtext>
        
        <!-- After -->
        <mml:mtext>A B</mml:mtext>
        ```
        
        #### 🔗 XRef Reference Issues
        ```xml
        <!-- Before (INVALID - space in rid) -->
        <xref ref-type="bibr" rid="b 21"> 21</xref>
        
        <!-- After (VALID) -->
        <xref ref-type="bibr" rid="b21"> 21</xref>
        ```
        
        #### 🔴 XML Parse Errors (with exact location)
        ```xml
        <!-- Before (INVALID - missing / in closing tag) -->
        <xref ref-type="bibr" rid="b6">6<xref>
        
        <!-- The validator will show exactly where the error is:
        👉 Line 7: <xref ref-type="bibr" rid="b6">6<xref>
                                                        ⬆️
        Problem area: ...6<xref>...
        -->
        
        <!-- After (VALID) -->
        <xref ref-type="bibr" rid="b6">6</xref>
        ```
        
        ### ⚠️ Common Errors to Watch For
        
        1. **Misspelled Tags**
           - ❌ `<overlin>` → ✅ `<overline>`
           - ❌ `<undeline>` → ✅ `<underline>`
           - ❌ `<itallic>` → ✅ `<italic>`
           - ❌ `<b>` → ✅ `<bold>` (though `<b>` is actually allowed in legacy mode)
        
        2. **Missing Namespace Declarations**
           - xlink, mml, xml namespaces must be declared
        
        3. **Incorrect Tag Closure**
           - `<italic>text<italic>` instead of `<italic>text</italic>`
           - `<xref ref-type="bibr" rid="b6">6<xref>` instead of `<xref ref-type="bibr" rid="b6">6</xref>`
        
        4. **Missing References**
           - `<xref rid="fig1">` but no `<fig id="fig1">`
        
        5. **Empty Elements**
           - `<p></p>` with no content
        
        6. **Invalid sec-type**
           - Use only allowed values from JATS specification
        
        7. **Empty MathML Base Expressions**
           - Elements like `<msub>`, `<msup>`, `<msubsup>` must have non-empty base expressions
        
        8. **Invalid XRef rid Attributes**
           - **CRITICAL**: IDs cannot contain spaces
           - ❌ `rid="b 21"` → ✅ `rid="b21"`
           - ❌ `rid="fig 1"` → ✅ `rid="fig1"`
           - ❌ `rid="table 3"` → ✅ `rid="table3"`
        """)

# Run the app
if __name__ == "__main__":
    # Initialize session state
    if 'fixed_xml' not in st.session_state:
        st.session_state['fixed_xml'] = None
    if 'validation_result' not in st.session_state:
        st.session_state['validation_result'] = None
    
    main()
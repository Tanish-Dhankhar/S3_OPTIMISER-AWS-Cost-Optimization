#ANALYSER.PY

import json
import os
import google.generativeai as genai
from datetime import datetime
import time
from typing import Dict, List, Optional
from dotenv import load_dotenv

# Import the prompts from the new prompts.py file
from prompts import SERVICE_ANALYSIS_PROMPT, COMBINER_ANALYSIS_PROMPT

# Load environment variables
load_dotenv(override=True)

class AWSCostLLMAnalyzer:
    def __init__(self):
        """Initialize GEMINI client and analysis settings"""
        # Configure GEMINI
        genai.configure(api_key=os.getenv('GEMINI_API_KEY'))
        self.model = genai.GenerativeModel('gemini-2.0-flash')
        
        # Analysis thresholds
        self.min_data_points = 10
        self.min_cost_threshold = 10.0
        
        # Use existing reports directory
        self.reports_dir = 'reports'
        
        # Generate timestamp for filename
        self.timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        print(f"📁 Reports will be saved to: {self.reports_dir}")

    def should_analyze_file(self, file_path: str) -> tuple[bool, str]:
        """
        Check if file meets analysis criteria
        Returns (should_analyze, reason)
        """
        try:
            with open(file_path, 'r') as f:
                data = json.load(f)
            
            # Check data points
            time_series_count = len(data.get('time_series', []))
            if time_series_count < self.min_data_points:
                return False, f"Insufficient data points: {time_series_count} < {self.min_data_points}"
            
            # Check cost threshold
            total_cost = data.get('metrics_summary', {}).get('total_cost', 0)
            if total_cost < self.min_cost_threshold:
                return False, f"Cost below threshold: ${total_cost:.2f} < ${self.min_cost_threshold}"
            
            return True, "Meets analysis criteria"
            
        except Exception as e:
            return False, f"Error reading file: {str(e)}"
    
    def analyze_single_service(self, file_path: str) -> Optional[Dict]:
        """
        Analyze a single service partition file with GEMINI
        """
        try:
            with open(file_path, 'r') as f:
                service_data = json.load(f)
            
            # Prepare prompt with data using the imported prompt variable
            data_json = json.dumps(service_data, indent=2)
            full_prompt = f"{SERVICE_ANALYSIS_PROMPT}\n\n{data_json}"
            
            print(f"   🤖 Analyzing {service_data.get('service_name', 'Unknown')} ({service_data.get('data_type', 'Unknown')})...")
            
            # Call GEMINI
            response = self.model.generate_content(full_prompt)
            
            # Parse JSON response
            try:
                # Extract JSON from response (handle potential markdown formatting)
                response_text = response.text
                if "```json" in response_text:
                    json_start = response_text.find("```json") + 7
                    json_end = response_text.find("```", json_start)
                    response_text = response_text[json_start:json_end]
                
                analysis_result = json.loads(response_text)
                
                # Add metadata
                analysis_result['analysis_timestamp'] = datetime.now().isoformat()
                analysis_result['source_file'] = os.path.basename(file_path)
                
                return analysis_result
                
            except json.JSONDecodeError as e:
                print(f"   ⚠️  JSON parsing error: {e}")
                # Return raw response if JSON parsing fails
                return {
                    "service_name": service_data.get('service_name', 'Unknown'),
                    "analysis_error": "JSON parsing failed",
                    "raw_response": response.text,
                    "source_file": os.path.basename(file_path)
                }
            
        except Exception as e:
            print(f"   ❌ Error analyzing {file_path}: {str(e)}")
            return None
    
    def analyze_all_partitions(self, partitions_dir: str) -> List[Dict]:
        """
        Analyze all partition files that meet criteria
        """
        if not os.path.exists(partitions_dir):
            print(f"❌ Partitions directory not found: {partitions_dir}")
            return []
        
        print(f"🔍 Scanning partition files in: {partitions_dir}")
        
        partition_files = [f for f in os.listdir(partitions_dir) if f.endswith('.json')]
        print(f"📄 Found {len(partition_files)} partition files")
        
        # Filter files based on criteria
        eligible_files = []
        skipped_files = []
        
        for file_name in partition_files:
            file_path = os.path.join(partitions_dir, file_name)
            should_analyze, reason = self.should_analyze_file(file_path)
            
            if should_analyze:
                eligible_files.append(file_path)
            else:
                skipped_files.append((file_name, reason))
                print(f"   ⏭️  Skipped {file_name}: {reason}")
        
        print(f"✅ {len(eligible_files)} files eligible for analysis")
        print(f"⏭️  {len(skipped_files)} files skipped")
        
        # Analyze eligible files
        all_analyses = []
        
        for i, file_path in enumerate(eligible_files, 1):
            print(f"\n🔬 [{i}/{len(eligible_files)}] Analyzing: {os.path.basename(file_path)}")
            
            analysis = self.analyze_single_service(file_path)
            if analysis:
                all_analyses.append(analysis)
                print(f"   ✅ Analysis completed for: {analysis.get('service_name', 'Unknown')}")
            
            # Rate limiting
            time.sleep(1)
        
        return all_analyses
    
    def consolidate_analyses(self, all_analyses: List[Dict]) -> str:
        """
        Use combiner LLM to consolidate all individual analyses into a text report
        """
        if not all_analyses:
            return "Error: No analyses to consolidate"
        
        print(f"\n🔄 Consolidating {len(all_analyses)} individual analyses...")
        
        # Prepare consolidated prompt using the imported prompt variable
        analyses_json = json.dumps(all_analyses, indent=2)
        full_prompt = f"{COMBINER_ANALYSIS_PROMPT}\n\n{analyses_json}"
        
        try:
            response = self.model.generate_content(full_prompt)
            
            # Return the text response directly
            consolidated_report = response.text
            
            # Clean up any markdown formatting if present
            if "```" in consolidated_report:
                # Remove markdown code blocks
                consolidated_report = consolidated_report.replace("```", "")
            
            return consolidated_report
            
        except Exception as e:
            print(f"❌ Error in consolidation: {str(e)}")
            return f"Error in consolidation: {str(e)}"
    
    def generate_final_report(self, consolidated_report: str, all_analyses: List[Dict]):
        """
        Generate final comprehensive report as text file in reports folder
        """
        print(f"\n📊 Generating final cost optimization report...")
        
        # Add header information to the report
        report_header = f"""
========================================
AWS COST OPTIMIZATION ANALYSIS REPORT
========================================
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Analysis Period: 30 Days Daily
========================================

"""
        
        # Combine header with consolidated report
        final_report_text = report_header + consolidated_report
        
        # Add footer with metadata
        report_footer = f"""

========================================
ANALYSIS METADATA
========================================
Individual Services Analyzed:
"""
        
        for analysis in all_analyses:
            service_name = analysis.get('service_name', 'Unknown')
            data_type = analysis.get('data_type', 'Unknown')
            cost = analysis.get('total_cost_analyzed', 0)
            efficiency = analysis.get('cost_efficiency_score', 'N/A')
            report_footer += f"• {service_name} ({data_type}): ${cost:.2f} - Grade: {efficiency}\n"
        
        report_footer += f"\nReport generated by AWS Cost LLM Analyzer\nAnalysis completed at: {datetime.now().isoformat()}"
        
        final_report_text += report_footer
        
        # Save as text file in reports folder with timestamp in filename
        report_filename = f'aws_cost_optimization_report_{self.timestamp}.txt'
        report_path = os.path.join(self.reports_dir, report_filename)
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(final_report_text)
        
        print(f"✅ Final report saved to: {report_path}")
        
        return final_report_text

def main():
    """
    Main function to run the complete LLM analysis pipeline
    """
    print("🚀 Starting AWS Cost Optimization LLM Analysis")
    print("=" * 60)
    
    # Initialize analyzer
    analyzer = AWSCostLLMAnalyzer()
    
    # Get partitions directory (adjust path as needed)
    partitions_dir = input("Enter path to partitions directory: ").strip()
    if not partitions_dir:
        # Default path pattern
        partitions_dir = "aws_cost_data_20250715_122203/partitions"
    
    # Step 1: Analyze all individual partitions
    print(f"\n🔬 Step 1: Individual Service Analysis")
    print("-" * 40)
    all_analyses = analyzer.analyze_all_partitions(partitions_dir)
    
    if not all_analyses:
        print("❌ No analyses completed. Exiting.")
        return
    
    # Step 2: Consolidate analyses
    print(f"\n🔄 Step 2: Consolidating Analyses")
    print("-" * 40)
    consolidated_report = analyzer.consolidate_analyses(all_analyses)
    
    # Step 3: Generate final report
    print(f"\n📊 Step 3: Final Report Generation")
    print("-" * 40)
    final_report = analyzer.generate_final_report(consolidated_report, all_analyses)
    
    # Summary
    print(f"\n✅ Analysis Complete!")
    print(f"📈 Services analyzed: {len(all_analyses)}")
    print(f"💰 Total cost analyzed: ${sum(a.get('total_cost_analyzed', 0) for a in all_analyses):.2f}")
    print(f"📁 Report saved in: {analyzer.reports_dir}")
    print(f"📄 Final report: aws_cost_optimization_report_{analyzer.timestamp}.txt")

if __name__ == "__main__":
    main()
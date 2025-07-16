#FETCHER.PY

import boto3
import json
import os
from datetime import datetime, timedelta
from dotenv import load_dotenv
import pandas as pd

# Load environment variables
load_dotenv()

class AWSCostDataExtractor:
    def __init__(self):
        """Initialize AWS Cost Explorer client"""
        self.ce_client = boto3.client(
            'ce',
            aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
            aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
            region_name=os.getenv('AWS_DEFAULT_REGION', 'us-east-1')
        )
        
        # These will be set by user input
        self.granularity = None
        self.start_date = None
        self.end_date = None
        self.analysis_period_days = None
        self.output_dir = None
        self.base_fetched_data_dir = None
    
    def get_user_input(self):
        """Get granularity and time period from user input"""
        print("🔧 AWS Cost Data Extraction Configuration")
        print("=" * 50)
        
        # Get granularity
        print("\n📊 Choose data granularity:")
        print("1. DAILY - Daily cost breakdown")
        print("2. MONTHLY - Monthly cost breakdown")
        
        while True:
            choice = input("\nEnter your choice (1-2): ").strip()
            if choice == '1':
                self.granularity = 'DAILY'
                break
            elif choice == '2':
                self.granularity = 'MONTHLY'
                break
            else:
                print("❌ Invalid choice. Please enter 1 or 2.")
        
        print(f"✅ Selected granularity: {self.granularity}")
        
        # Get time period
        print("\n📅 Choose time period method:")
        print("1. Enter specific start and end dates")
        print("2. Enter number of days back from today")
        
        while True:
            method = input("\nEnter your choice (1-2): ").strip()
            if method == '1':
                self._get_specific_dates()
                break
            elif method == '2':
                self._get_days_back()
                break
            else:
                print("❌ Invalid choice. Please enter 1 or 2.")
        
        # Calculate analysis period in days
        start_dt = datetime.strptime(self.start_date, '%Y-%m-%d')
        end_dt = datetime.strptime(self.end_date, '%Y-%m-%d')
        self.analysis_period_days = (end_dt - start_dt).days
        
        print(f"✅ Analysis period: {self.start_date} to {self.end_date} ({self.analysis_period_days} days)")
        
        # Create output directory
        self._create_output_directory()
        
        # Display summary
        print(f"\n📋 Configuration Summary:")
        print(f"   📊 Granularity: {self.granularity}")
        print(f"   📅 Start Date: {self.start_date}")
        print(f"   📅 End Date: {self.end_date}")
        print(f"   📊 Period: {self.analysis_period_days} days")
        print(f"   📁 Output Directory: {self.output_dir}")
        
        # Confirm before proceeding
        confirm = input("\nProceed with data extraction? (y/n): ").strip().lower()
        if confirm != 'y':
            print("❌ Extraction cancelled.")
            return False
        
        return True
    
    def _get_specific_dates(self):
        """Get specific start and end dates from user"""
        print("\n📅 Enter dates in YYYY-MM-DD format")
        
        while True:
            start_input = input("Start date: ").strip()
            try:
                datetime.strptime(start_input, '%Y-%m-%d')
                self.start_date = start_input
                break
            except ValueError:
                print("❌ Invalid date format. Please use YYYY-MM-DD (e.g., 2024-01-15)")
        
        while True:
            end_input = input("End date: ").strip()
            try:
                end_dt = datetime.strptime(end_input, '%Y-%m-%d')
                start_dt = datetime.strptime(self.start_date, '%Y-%m-%d')
                
                if end_dt <= start_dt:
                    print("❌ End date must be after start date.")
                    continue
                
                if end_dt > datetime.now():
                    print("❌ End date cannot be in the future.")
                    continue
                
                self.end_date = end_input
                break
            except ValueError:
                print("❌ Invalid date format. Please use YYYY-MM-DD (e.g., 2024-01-15)")
    
    def _get_days_back(self):
        """Get number of days back from today"""
        while True:
            try:
                days_back = int(input("\nEnter number of days back from today: ").strip())
                if days_back <= 0:
                    print("❌ Number of days must be positive.")
                    continue
                
                if days_back > 365:
                    print("⚠️  Warning: Requesting more than 365 days of data.")
                    confirm = input("Continue? (y/n): ").strip().lower()
                    if confirm != 'y':
                        continue
                
                end_date = datetime.now().date()
                start_date = end_date - timedelta(days=days_back)
                
                self.start_date = start_date.strftime('%Y-%m-%d')
                self.end_date = end_date.strftime('%Y-%m-%d')
                break
                
            except ValueError:
                print("❌ Please enter a valid number.")
    
    def _create_output_directory(self):
        """Create timestamped output directory inside existing fetched_data folder"""
        # Get the directory where the script is located
        script_dir = os.path.dirname(os.path.abspath(__file__))
        
        # Use existing fetched_data directory
        self.base_fetched_data_dir = os.path.join(script_dir, 'fetched_data')
        
        # Verify fetched_data folder exists
        if not os.path.exists(self.base_fetched_data_dir):
            raise FileNotFoundError(f"❌ fetched_data folder not found at: {self.base_fetched_data_dir}")
        
        # Create timestamped subdirectory
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        granularity_str = self.granularity.lower()
        
        folder_name = f'aws_cost_data_{self.analysis_period_days}days_{granularity_str}_{timestamp}'
        self.output_dir = os.path.join(self.base_fetched_data_dir, folder_name)
        os.makedirs(self.output_dir, exist_ok=True)
        
        print(f"📁 Using existing fetched_data directory: {self.base_fetched_data_dir}")
        print(f"📁 Output directory created: {self.output_dir}")
    
    def get_analysis_description(self):
        """Get formatted description of analysis parameters"""
        return f"{self.analysis_period_days} days ({self.granularity.lower()} granularity)"
    
    def extract_cost_data_by_service_and_usage(self):
        """
        Extract cost data grouped by SERVICE and USAGE_TYPE
        This provides detailed service-level breakdown with usage patterns
        """
        try:
            response = self.ce_client.get_cost_and_usage(
                TimePeriod={
                    'Start': self.start_date,
                    'End': self.end_date
                },
                Granularity=self.granularity,
                Metrics=['BlendedCost', 'UsageQuantity', 'UnblendedCost'],
                GroupBy=[
                    {'Type': 'DIMENSION', 'Key': 'SERVICE'},
                    {'Type': 'DIMENSION', 'Key': 'USAGE_TYPE'}
                ]
            )
            
            print(f"✅ Successfully fetched SERVICE & USAGE_TYPE data for {self.start_date} to {self.end_date} ({self.get_analysis_description()})")
            return self._process_response(response, 'service_usage')
            
        except Exception as e:
            print(f"❌ Error fetching SERVICE & USAGE_TYPE data: {str(e)}")
            return None
    
    def extract_cost_data_by_service_and_region(self):
        """
        Extract cost data grouped by SERVICE and REGION
        This provides geographic distribution of costs per service
        """
        try:
            response = self.ce_client.get_cost_and_usage(
                TimePeriod={
                    'Start': self.start_date,
                    'End': self.end_date
                },
                Granularity=self.granularity,
                Metrics=['BlendedCost', 'UsageQuantity', 'UnblendedCost'],
                GroupBy=[
                    {'Type': 'DIMENSION', 'Key': 'SERVICE'},
                    {'Type': 'DIMENSION', 'Key': 'REGION'}
                ]
            )
            
            print(f"✅ Successfully fetched SERVICE & REGION data for {self.start_date} to {self.end_date} ({self.get_analysis_description()})")
            return self._process_response(response, 'service_region')
            
        except Exception as e:
            print(f"❌ Error fetching SERVICE & REGION data: {str(e)}")
            return None
    
    def extract_cost_data_by_service_and_instance_type(self):
        """
        Extract cost data grouped by SERVICE and INSTANCE_TYPE
        This is particularly useful for EC2 rightsizing analysis
        """
        try:
            # Filter for compute services that have instance types
            response = self.ce_client.get_cost_and_usage(
                TimePeriod={
                    'Start': self.start_date,
                    'End': self.end_date
                },
                Granularity=self.granularity,
                Metrics=['BlendedCost', 'UsageQuantity', 'UnblendedCost'],
                GroupBy=[
                    {'Type': 'DIMENSION', 'Key': 'SERVICE'},
                    {'Type': 'DIMENSION', 'Key': 'INSTANCE_TYPE'}
                ],
                Filter={
                    'Dimensions': {
                        'Key': 'SERVICE',
                        'Values': [
                            'Amazon Elastic Compute Cloud - Compute',
                            'Amazon Relational Database Service',
                            'Amazon ElastiCache',
                            'Amazon Elasticsearch Service'
                        ]
                    }
                }
            )
            
            print(f"✅ Successfully fetched SERVICE & INSTANCE_TYPE data for {self.start_date} to {self.end_date} ({self.get_analysis_description()})")
            return self._process_response(response, 'service_instance')
            
        except Exception as e:
            print(f"❌ Error fetching SERVICE & INSTANCE_TYPE data: {str(e)}")
            return None
    
    def extract_cost_data_by_service_and_tags(self, tag_key):
        """
        Extract cost data grouped by SERVICE and a specific TAG
        Useful for cost allocation by teams, environments, projects
        """
        try:
            response = self.ce_client.get_cost_and_usage(
                TimePeriod={
                    'Start': self.start_date,
                    'End': self.end_date
                },
                Granularity=self.granularity,
                Metrics=['BlendedCost', 'UsageQuantity', 'UnblendedCost'],
                GroupBy=[
                    {'Type': 'DIMENSION', 'Key': 'SERVICE'},
                    {'Type': 'TAG', 'Key': tag_key}
                ]
            )
            
            print(f"✅ Successfully fetched SERVICE & TAG({tag_key}) data for {self.start_date} to {self.end_date} ({self.get_analysis_description()})")
            return self._process_response(response, f'service_tag_{tag_key}')
            
        except Exception as e:
            print(f"❌ Error fetching SERVICE & TAG({tag_key}) data: {str(e)}")
            return None
    
    def _process_response(self, response, data_type):
        """Process API response into structured format for LLM analysis"""
        processed_data = {
            'data_type': data_type,
            'analysis_config': {
                'granularity': self.granularity,
                'period_days': self.analysis_period_days,
                'start_date': self.start_date,
                'end_date': self.end_date,
                'description': self.get_analysis_description()
            },
            'group_definitions': response.get('GroupDefinitions', []),
            'results_by_time': [],
            'summary': {
                'total_cost': 0,
                'total_usage': 0,
                'services': set(),
                'time_periods': len(response.get('ResultsByTime', []))
            }
        }
        
        for result in response.get('ResultsByTime', []):
            time_period = result.get('TimePeriod', {})
            
            period_data = {
                'start_date': time_period.get('Start'),
                'end_date': time_period.get('End'),
                'total_cost': float(result.get('Total', {}).get('BlendedCost', {}).get('Amount', 0)),
                'groups': []
            }
            
            for group in result.get('Groups', []):
                group_keys = group.get('Keys', [])
                metrics = group.get('Metrics', {})
                
                # Extract service name (always first key)
                service = group_keys[0] if group_keys else 'Unknown'
                processed_data['summary']['services'].add(service)
                
                group_data = {
                    'service': service,
                    'secondary_dimension': group_keys[1] if len(group_keys) > 1 else None,
                    'blended_cost': float(metrics.get('BlendedCost', {}).get('Amount', 0)),
                    'unblended_cost': float(metrics.get('UnblendedCost', {}).get('Amount', 0)),
                    'usage_quantity': float(metrics.get('UsageQuantity', {}).get('Amount', 0)),
                    'usage_unit': metrics.get('UsageQuantity', {}).get('Unit', 'N/A')
                }
                
                period_data['groups'].append(group_data)
                processed_data['summary']['total_cost'] += group_data['blended_cost']
                processed_data['summary']['total_usage'] += group_data['usage_quantity']
            
            processed_data['results_by_time'].append(period_data)
        
        processed_data['summary']['services'] = list(processed_data['summary']['services'])
        return processed_data
    
    def save_data_to_json(self, data, filename):
        """Save processed data to JSON file in the output directory"""
        if data:
            filepath = os.path.join(self.output_dir, filename)
            with open(filepath, 'w') as f:
                json.dump(data, f, indent=2, default=str)
            print(f"💾 Data saved to {filepath}")
    
    def get_period_descriptor(self):
        """Get appropriate period descriptor based on granularity"""
        if self.granularity == 'DAILY':
            return 'daily'
        elif self.granularity == 'MONTHLY':
            return 'monthly'
        else:
            return self.granularity.lower()
    
    def partition_data_by_service(self, data):
        """
        Partition data by service for individual LLM analysis
        Returns dictionary with service names as keys
        """
        if not data:
            return {}
        
        partitioned_data = {}
        period_descriptor = self.get_period_descriptor()
        
        for time_result in data['results_by_time']:
            for group in time_result['groups']:
                service = group['service']
                
                if service not in partitioned_data:
                    partitioned_data[service] = {
                        'service_name': service,
                        'data_type': data['data_type'],
                        'analysis_period': f'{self.analysis_period_days}_days_{period_descriptor}',
                        'analysis_config': data['analysis_config'],
                        'time_series': [],
                        'metrics_summary': {
                            'total_cost': 0,
                            'total_usage': 0,
                            'avg_period_cost': 0,
                            'peak_usage': 0,
                            'cost_trend': 'stable'  # Will be calculated
                        }
                    }
                
                # Add time series data
                partitioned_data[service]['time_series'].append({
                    'date': time_result['start_date'],
                    'secondary_dimension': group['secondary_dimension'],
                    'blended_cost': group['blended_cost'],
                    'unblended_cost': group['unblended_cost'],
                    'usage_quantity': group['usage_quantity'],
                    'usage_unit': group['usage_unit']
                })
                
                # Update metrics
                partitioned_data[service]['metrics_summary']['total_cost'] += group['blended_cost']
                partitioned_data[service]['metrics_summary']['total_usage'] += group['usage_quantity']
                partitioned_data[service]['metrics_summary']['peak_usage'] = max(
                    partitioned_data[service]['metrics_summary']['peak_usage'],
                    group['usage_quantity']
                )
        
        # Calculate averages and trends
        for service_data in partitioned_data.values():
            time_periods = len(service_data['time_series'])
            if time_periods > 0:
                service_data['metrics_summary']['avg_period_cost'] = (
                    service_data['metrics_summary']['total_cost'] / time_periods
                )
                
                # Calculate cost trend
                if time_periods >= 2:
                    period_costs = [item['blended_cost'] for item in service_data['time_series']]
                    first_half = sum(period_costs[:len(period_costs)//2])
                    second_half = sum(period_costs[len(period_costs)//2:])
                    
                    if second_half > first_half * 1.1:
                        service_data['metrics_summary']['cost_trend'] = 'increasing'
                    elif second_half < first_half * 0.9:
                        service_data['metrics_summary']['cost_trend'] = 'decreasing'
                    else:
                        service_data['metrics_summary']['cost_trend'] = 'stable'
        
        return partitioned_data

def main():
    """Main function to demonstrate data extraction"""
    extractor = AWSCostDataExtractor()
    
    print("🚀 AWS Cost Data Extraction Tool")
    print("=" * 60)
    
    # Get user configuration
    if not extractor.get_user_input():
        return
    
    print(f"\n🚀 Starting AWS Cost Data Extraction ({extractor.get_analysis_description()})...")
    print("=" * 60)
    
    # Extract different combinations of data
    print("\n1. Extracting SERVICE & USAGE_TYPE data...")
    service_usage_data = extractor.extract_cost_data_by_service_and_usage()
    if service_usage_data:
        extractor.save_data_to_json(service_usage_data, 'service_usage_data.json')
    
    print("\n2. Extracting SERVICE & REGION data...")
    service_region_data = extractor.extract_cost_data_by_service_and_region()
    if service_region_data:
        extractor.save_data_to_json(service_region_data, 'service_region_data.json')
    
    print("\n3. Extracting SERVICE & INSTANCE_TYPE data...")
    service_instance_data = extractor.extract_cost_data_by_service_and_instance_type()
    if service_instance_data:
        extractor.save_data_to_json(service_instance_data, 'service_instance_data.json')
    
    print("\n4. Extracting SERVICE & TAG data (Environment)...")
    service_tag_data = extractor.extract_cost_data_by_service_and_tags('Environment')
    if service_tag_data:
        extractor.save_data_to_json(service_tag_data, 'service_tag_environment.json')
    
    # Create partitions directory inside the output directory
    partitions_dir = os.path.join(extractor.output_dir, 'partitions')
    os.makedirs(partitions_dir, exist_ok=True)
    print(f"\n📁 Created partitions directory: {partitions_dir}")
    
    # Demonstrate data partitioning for LLM analysis
    print("\n5. Partitioning data by service for LLM analysis...")
    all_partitioned_data = {}
    
    # Process each data type and create partitions
    data_sources = [
        (service_usage_data, 'usage'),
        (service_region_data, 'region'),
        (service_instance_data, 'instance'),
        (service_tag_data, 'tag')
    ]
    
    for data, data_type in data_sources:
        if data:
            partitioned_data = extractor.partition_data_by_service(data)
            
            # Save individual service partitions
            for service, service_data in partitioned_data.items():
                safe_service_name = service.replace(' ', '_').replace('-', '_').lower()
                filename = f'{safe_service_name}_{data_type}_partition.json'
                filepath = os.path.join(partitions_dir, filename)
                
                with open(filepath, 'w') as f:
                    json.dump(service_data, f, indent=2, default=str)
                print(f"   📄 {service} ({data_type}): {len(service_data['time_series'])} data points → {filename}")
            
            # Merge with overall partitioned data
            for service, service_data in partitioned_data.items():
                if service not in all_partitioned_data:
                    all_partitioned_data[service] = {
                        'service_name': service,
                        'analysis_config': service_data['analysis_config'],
                        'data_types': [],
                        'combined_metrics': {
                            'total_cost_all_types': 0,
                            'analysis_period': f'{extractor.analysis_period_days}_days_{extractor.get_period_descriptor()}'
                        }
                    }
                all_partitioned_data[service]['data_types'].append({
                    'type': data_type,
                    'total_cost': service_data['metrics_summary']['total_cost'],
                    'avg_period_cost': service_data['metrics_summary']['avg_period_cost'],
                    'cost_trend': service_data['metrics_summary']['cost_trend']
                })
                all_partitioned_data[service]['combined_metrics']['total_cost_all_types'] += service_data['metrics_summary']['total_cost']
    
    # Save combined service summary
    if all_partitioned_data:
        summary_filepath = os.path.join(extractor.output_dir, 'services_summary.json')
        with open(summary_filepath, 'w') as f:
            json.dump(all_partitioned_data, f, indent=2, default=str)
        print(f"\n📊 Combined services summary saved to: {summary_filepath}")
    
    print(f"\n📊 Data Summary:")
    print(f"   🏢 Total unique services found: {len(all_partitioned_data)}")
    print(f"   📅 Analysis period: {extractor.get_analysis_description()}")
    print(f"   📁 Base directory: {extractor.base_fetched_data_dir}")
    print(f"   📁 Output directory: {extractor.output_dir}")
    print(f"   📄 Partition files: {partitions_dir}")
    
    if all_partitioned_data:
        print(f"\n🎯 Services ready for LLM analysis:")
        for service, data in all_partitioned_data.items():
            total_cost = data['combined_metrics']['total_cost_all_types']
            data_types = [dt['type'] for dt in data['data_types']]
            print(f"   • {service}: ${total_cost:.2f} (Data: {', '.join(data_types)})")
    
    print(f"\n✅ {extractor.get_analysis_description().title()} Cost Analysis Completed!")
    print("🤖 Ready for GEMINI LLM analysis phase...")
    print(f"📋 Next step: Feed partition files to individual LLM instances")

if __name__ == "__main__":
    main()
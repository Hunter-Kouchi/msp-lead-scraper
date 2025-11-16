import json
from datetime import datetime

def remove_duplicates(input_file, output_file=None):
    """
    Remove duplicate companies from the JSON file.
    Duplicates are identified by profile_url (most reliable unique identifier)
    """
    
    # Read the input file
    print(f"Reading {input_file}...")
    with open(input_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    companies = data.get('companies', [])
    original_count = len(companies)
    print(f"Original count: {original_count} companies")
    
    # Remove duplicates based on profile_url
    seen_urls = set()
    unique_companies = []
    duplicates = []
    
    for company in companies:
        profile_url = company.get('name', '')
        
        if profile_url and profile_url not in seen_urls:
            seen_urls.add(profile_url)
            unique_companies.append(company)
        else:
            duplicates.append(company)
    
    # Create output filename if not provided
    if output_file is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = f"clutch_companies_cleaned_{timestamp}.json"
    
    # Save cleaned data
    cleaned_data = {
        'total_companies': len(unique_companies),
        'last_updated': datetime.now().isoformat(),
        'duplicates_removed': original_count - len(unique_companies),
        'companies': unique_companies
    }
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(cleaned_data, f, indent=2, ensure_ascii=False)
    
    # Print summary
    print(f"\n{'='*70}")
    print("DUPLICATE REMOVAL SUMMARY")
    print(f"{'='*70}")
    print(f"Original companies: {original_count}")
    print(f"Unique companies: {len(unique_companies)}")
    print(f"Duplicates removed: {original_count - len(unique_companies)}")
    print(f"\nCleaned data saved to: {output_file}")
    
    # Show some duplicate examples if any
    if duplicates:
        print(f"\n{'='*70}")
        print("SAMPLE OF REMOVED DUPLICATES:")
        print(f"{'='*70}")
        for i, dup in enumerate(duplicates[:5], 1):
            print(f"{i}. {dup.get('name', 'Unknown')}")
            print(f"   URL: {dup.get('profile_url', 'N/A')}")
        
        if len(duplicates) > 5:
            print(f"\n... and {len(duplicates) - 5} more duplicates")
    
    return output_file


def main():
    # You can change this to your actual filename
    input_file = input("Enter the JSON file name to clean (e.g., clutch_companies_20251115_170547.json): ").strip()
    
    try:
        output_file = remove_duplicates(input_file)
        print(f"\n✓ Done! Cleaned file created: {output_file}")
    except FileNotFoundError:
        print(f"\n❌ Error: File '{input_file}' not found!")
    except json.JSONDecodeError:
        print(f"\n❌ Error: '{input_file}' is not a valid JSON file!")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
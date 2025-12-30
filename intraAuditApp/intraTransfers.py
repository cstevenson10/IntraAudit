"""
IntraAudit Transfer Manager - Core audit logic for processing PDF transfers
Copyright (c) 2025 Connor Stevenson. All Rights Reserved.
Email: connordstevenson1@gmail.com

This file is part of proprietary software. Unauthorized copying, modification,
distribution, or use is strictly prohibited.
"""

import json
from typing import List, Dict, Tuple
from collections import defaultdict
import pdfplumber
import re


STORE_NUMBERS = {
    '7493', '7729', '7731', '7734', '7759', '7768', '7769', '7810', '7816', '7822',
    '7859', '7860', '7861', '7862', '7867', '7870', '7873', '7881', '7882', '7890',
    '7891', '7892', '7913', '7914', '7921', '7939', '7973', '8123', '8147', '8161',
    '8187', '8206', '8209', '8225', '8229', '8232', '8237', '8258', '8264', '8302',
    '8307', '8330', '8333', '8344', '8372', '8382', '8435', '8488', '8539', '8552',
    '8554', '8681', '8687'
}

STORE_ALIASES = {
    "7867": ["telegraph"],
    "8123": ["telephone"],
    "8225": ["ojai"],
    "8307": ["vineyard"],
    "8344": ["pleasant valley", "pv"],
    "7860": ["channel islands"],
    "7861": ["avenue", "ave"],
    "7862": ["ox blvd"],
    "7493": ["wasco"],
    "7731": ["delano"],
    "7759": ["hanford"],
    "7768": ["porterville"],
    "7769": ["houston", "houston ave"],
    "8161": ["lemoore"],
    "8187": ["tulare"],
    "8209": ["taft", "kern"],
    "8237": ["rosedale", "rosedale hwy"],
    "8435": ["tehachapi"],
    "8552": ["coffee", "coffee rd"],
    "7890": ["slo", "san luis obispo"],
    "7891": ["ag", "arroyo grande"],
    "8147": ["los osos"],
    "8206": ["atascadero"],
    "8264": ["paso", "paso robles"],
    "8372": ["morro bay", "morro"],
    "8488": ["nipomo"],
    "7913": ["bay point"],
    "7914": ["rohnert park", "rohnert"],
    "7973": ["pittsburg"],
    "8229": ["stony point", "santa rosa"],
    "8554": ["vallejo"],
    "7729": ["fillmore"],
    "7734": ["stearns"],
    "7810": ["santa paula", "sp"],
    "7822": ["la", "la ave", "los angeles", "los angeles ave"],
    "7859": ["cam", "camarillo"],
    "8330": ["moorpark"],
    "7816": ["cliff", "cliff dr"],
    "7870": ["isla vista", "iv"],
    "7873": ["milpas"],
    "7881": ["main"],
    "7882": ["lompoc"],
    "7892": ["orcutt", "orcutt rd"],
    "8232": ["patterson"],
    "8258": ["state", "state st", "state street"],
    "8333": ["solvang"],
    "8687": ["base", "vandenberg"],
    "7921": ["newark"],
    "8681": ["milpitas"],
    "8539": ["richmond"],
    "8382": ["clares", "capitola"],
    "8302": ["watson", "watsonville"],
    "7939": ["fremont"]
}

class TransferManager:
    def __init__(self):
        # Dictionary to hold transfers in the format {(source, target, direction): [(amount, date), ...]}
        self.transfers: Dict[Tuple[str, str, str], List[Tuple[float, str]]] = defaultdict(list)
        self.transfers_processed = 0

    @staticmethod
    def extract_store_number(text):
        '''Extracts the store number from a 'Intra Store Transfer' line in a line of text.'''
        if not isinstance(text, str):
            return None

        # Search for store numbers
        pattern = r'(?:' + '|'.join(STORE_NUMBERS) + r')' # NOTE: Purposely naive to match things like 'to7493' or '7493.0'
        matches = re.findall(pattern, text)
        if len(matches) > 1:
            # More than one match found
            print(f"DEBUG: Multiple store numbers found in line: {text}. Using first match: {matches[0]}")
            return matches[0]  # Return the first match if multiple found
        elif len(matches) == 1:
            # Exactly one match found (desired case)
            return matches[0]
        else:
            # If no store number found, check for aliases
            text_clean = re.sub(r"[^a-zA-Z0-9\s]", " ", text.lower())
            for store, aliases in STORE_ALIASES.items(): 
                for alias in aliases:
                    if re.search(rf"\b{alias.lower()}\b", text_clean): # TODO: error report for multiple matches
                        return store
            return None

    def process_files(self, pdf_files: List) -> Dict:
        """Processes a list of PDF files to extract transfers."""
        for pdf_file in pdf_files:
            self.extract_transfers_from_pdf(pdf_file)
        return self.classify_transfers(20)

    def _detect_transfer_as_food_delivery(self, matches, text):
        pattern = r"Food Delivery (\d{1,2}/\d{1,2}/\d{4}) (.+?) \$(.+?) ([+-])"
        new_matches = re.findall(pattern, text)
        for match in new_matches:
            # Search for store number
            if re.search(r'(?:SCA|NCA)', match[1], re.IGNORECASE):
                # Skip if line contains SCA or NCA
                continue

            store_num_pattern = r'\b(?:' + '|'.join(STORE_NUMBERS) + r')\b'  #TODO: will probably have to get store numbers/aliases from DB connect to user
            store_num_match = re.search(store_num_pattern, match[1])
            if store_num_match:
                matches.append((match[0], store_num_match.group(0), match[2], match[3]))
                print(f"DEBUG: Detected food delivery transfer with code: {match[0]} {store_num_match.group(0)} {match[2]} {match[3]} in: {match}")
                self.transfers_processed += 1
            else:
                # Search for store aliases
                text_clean = re.sub(r"[^a-zA-Z0-9\s]", " ", match[1].lower())
                for store, aliases in STORE_ALIASES.items(): 
                    for alias in aliases:
                        if re.search(rf"\b{alias.lower()}\b", text_clean): # TODO: error report for multiple matches
                            matches.append((match[0], store, match[2], match[3]))
                            print(f"DEBUG: Detected food delivery transfer with alias: {match[0]} {store} {match[2]} {match[3]} in: {match}")
                            self.transfers_processed += 1

    def extract_transfers_from_pdf(self, pdf_file):
        """Parses a PDF file and yields transaction data."""
        # Get pk (store code) of reporting store
        reporting_store_pk = re.search(r' (\d{4})-', pdf_file.name) # TODO: add detection through other means, This way kinda sus
        if not reporting_store_pk:
            print(f"DEBUG: Reporting store code not found in PDF {pdf_file.name}. Skipping...") # TODO: log error
            return

        reporting_store_pk = reporting_store_pk.group(1)

        try:
            with pdfplumber.open(pdf_file) as pdf:
                for page in pdf.pages:
                    # Get the text from the page
                    text = page.extract_text()
                    if not text:
                        continue
                    # Capture all intra-store transfer lines
                    pattern =  r"Intra Store Transfer \((?:Buy|Sell)\) (\d{1,2}/\d{1,2}/\d{4}) (.+?) \$(.+?) ([+-])"
                    matches = re.findall(pattern, text)
                    self._detect_transfer_as_food_delivery(matches, text)  # Check for transfers labeled as food delivery
                    # TRANSFERS_PROCESSED += len(matches)  NOTE: if I make this a class and import it i should track how many transfers are processed
                    for match in matches:
                        # Extract the date, direction, target store, and amount from each intra-store transfer
                        date = match[0] 
                        amount = float(match[2].replace(",", ""))  # Amount in dollars
                        direction = "buy" if match[3] == "+" else "sell"
                        target_store_pk = TransferManager.extract_store_number(match[1])  # Store number

                    #TODO: make sure this is a valid store number
                        # Append to intra-store transfer to transfers list
                        if direction and amount is not None and target_store_pk and date:
                            self.add_transfer(reporting_store_pk, target_store_pk, direction, amount, date)
                        else:
                            #TODO: log error -- Missing required fields to create transfer object
                            pass
        except Exception as e:
            print(f"Error processing PDF {pdf_file.name}: {e}") # TODO: log error


    def add_transfer(self, reporting_store: str, target_store: str, direction: str, amount: float, date: str):
        """Add a transfer to the manager"""
        # TODO: add more validation, like checking if stores are valid
        # Validation
        if direction.lower() not in ["buy", "sell"]:
            raise ValueError(f"Invalid direction: {direction}")
        if amount < 0:
            raise ValueError(f"Amount must be positive: {amount}")

        key = (reporting_store, target_store, direction.lower())
        self.transfers[key].append((amount, date))
        self.transfers_processed += 1
    
    def get_transfers_by_stores(self, source: str, target: str, direction: str) -> List[Tuple[float, str]]:
        """Get all transfers between specific stores in a specific direction"""
        key = (source, target, direction)
        return self.transfers.get(key, [])
    
    def get_reverse_key(self, reporting_store: str, target_store: str, direction: str) -> Tuple[str, str, str]:
        """Get the key for the reciprocal transfer"""
        reverse_direction = "sell" if direction == "buy" else "buy"
        return (target_store, reporting_store, reverse_direction)
    
    def find_reciprocal_transfers(self, reporting_store: str, target_store: str, direction: str) -> List[Tuple[float, str]]:
        """Find reciprocal transfers for a given transfer key"""
        reverse_key = self.get_reverse_key(reporting_store, target_store, direction)
        return self.get_transfers_by_stores(reverse_key[0], reverse_key[1], reverse_key[2])

    def _find_all_matches(self, source_entries, target_entries, threshold) -> Tuple[List[Tuple[Tuple[float, str], str]], List[Tuple[Tuple[float, str], str]], List[Tuple[Tuple, str]]]:
        """
        Performs a one-to-one match of the closest numbers between two lists.

        Returns three lists:
        1. Matched pairs within the threshold.
        2. Closest pairs that were outside the threshold.
        3. All numbers from both lists that were not paired, with their origin.
        """
        # Get all potential matches
        potential_matches = []              # list of (diff, (s_amt, s_date), (t_amt, t_date))
        for s_entry in source_entries:
            for t_entry in target_entries:
                diff = abs(s_entry[0] - t_entry[0])
                potential_matches.append((diff, s_entry, t_entry))

        potential_matches.sort()

        within_threshold = []
        outside_threshold = []

        while source_entries and target_entries and potential_matches:
            diff, s_entry, t_entry = potential_matches.pop(0)
            if s_entry not in source_entries or t_entry not in target_entries:
                continue
            source_entries.remove(s_entry)
            target_entries.remove(t_entry)

            if diff <= threshold:
                within_threshold.append((s_entry, t_entry))
            else:
                outside_threshold.append((s_entry, t_entry))

        unmatched = []
        # Find and label unmatched source numbers
        for s_entry in source_entries:
            unmatched.append((s_entry, 'source'))
        # Find and label unmatched target numbers
        for t_entry in target_entries:
            unmatched.append((t_entry, 'target'))

        return within_threshold, outside_threshold, unmatched
    
    def classify_transfers(self, tolerance: float = 20) -> Dict[str, List]:
        """Classify all transfers into matched, mismatched, and unreciprocated
            Return:  {"matched": [source_store, source_amount, date, target_store, target_amount, date], 
                      "mismatched": [source_store, source_amount, date, target_store, target_amount, date, direction], 
                      "unreciprocated": [source_store, target_store, direction, amount, date]}
        """
        results = {"matched": [], "mismatched": [], "unreciprocated": []}
        processed = set()
        
        for transfer_key in self.transfers:
            if transfer_key in processed:
                continue

            source_store, target_store, direction = transfer_key
            reverse_key = self.get_reverse_key(source_store, target_store, direction)
            reciprocals = self.find_reciprocal_transfers(source_store, target_store, direction)

            if not reciprocals:
                # Add all transfers with this key to unreciprocated
                for amount_entry in self.transfers[transfer_key]:
                    results["unreciprocated"].append((*transfer_key, *amount_entry))
                processed.add(transfer_key)
            else:
                # Find best matches within tolerance
                sourceEntries = self.get_transfers_by_stores(source_store, target_store, direction)
                matched_pairs, mismatched_pairs, unmatched = self._find_all_matches(sourceEntries.copy(), reciprocals.copy(), tolerance) # copy to avoid modifying original lists

                if matched_pairs:
                    # Classify matched pairs
                    for source_entry, target_entry in matched_pairs:
                        results["matched"].append((source_store, *source_entry, target_store, *target_entry, direction))
                if mismatched_pairs:
                    # Classify mismatched pairs
                    for source_entry, target_entry in mismatched_pairs:
                        results["mismatched"].append((source_store, *source_entry, target_store, *target_entry, direction))
                if unmatched:
                    # Classify unmatched amounts
                    for amt_entry, origin in unmatched:
                        if origin == 'source':
                            results["unreciprocated"].append((*transfer_key, *amt_entry))
                        else:
                            results["unreciprocated"].append((*reverse_key, *amt_entry))

                processed.add(transfer_key)
                processed.add(reverse_key)

        return results

    def clear(self):
        self.transfers.clear()
        self.transfers_processed = 0
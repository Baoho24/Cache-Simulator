import argparse
import sys

# Constants for the cache configuration 
NUM_SETS = 0  # Configure number of sets
ASSOC = 0     # Configure cache associativity
BLOCK_SIZE = 64  # 64 bytes as block size

# Define the arrays for the cache simulation 
tag_array = []
lru_position = []
dirty = []

# Variables to maintain the simulation statistics 
Hit = 0
Miss = 0

# Add more global variables that we need in this project
valid_bits = []
memory_reads_count = 0
memory_writes_count = 0
fifo_pointers = []
REPLACEMENT_POLICY = 0
WRITE_POLICY = 0

def initialize_cache(cache_size, assoc, replacement, wb):
    global NUM_SETS, ASSOC, REPLACEMENT_POLICY, WRITE_POLICY
    global tag_array, lru_position, dirty, valid_bits, fifo_pointers
    global Hit, Miss, memory_reads_count, memory_writes_count
    
    NUM_SETS = cache_size // (assoc * BLOCK_SIZE)
    ASSOC = assoc
    REPLACEMENT_POLICY = replacement
    WRITE_POLICY = wb
    
    # Initialize arrays
    # tag_array - stores the memory address tags for each cache block
    tag_array = []
    for set_number in range(NUM_SETS):
        ways_in_set = []
        for way_number in range(ASSOC):
            ways_in_set.append(0)  # Start with tag 0 (empty)
        tag_array.append(ways_in_set)
    
    # lru_position - tracks how recently each block was used (for LRU replacement)
    lru_position = []
    for set_number in range(NUM_SETS):
        lru_counters = []
        for way_number in range(ASSOC):
            lru_counters.append(0)  # Start all counters at 0
        lru_position.append(lru_counters)
    
    # dirty - tracks which blocks have been modified (for write-back policy)
    dirty = []
    for set_number in range(NUM_SETS):
        dirty_status = []
        for way_number in range(ASSOC):
            dirty_status.append(False)  # Start all blocks as clean
        dirty.append(dirty_status)
    
    # valid_bits - tracks which cache blocks actually contain valid data
    valid_bits = []
    for set_number in range(NUM_SETS):
        valid_status = []
        for way_number in range(ASSOC):
            valid_status.append(False)  # Start all blocks as empty/invalid
        valid_bits.append(valid_status)
    
    # fifo_pointers - tracks which block to replace next for FIFO policy
    fifo_pointers = []
    for set_number in range(NUM_SETS):
        fifo_pointers.append(0)  # Each set starts pointing to way 0
    
    # Reset statistics to 0
    Hit = 0
    Miss = 0
    memory_reads_count = 0
    memory_writes_count = 0

def update_lru(address):
    global tag_array, valid_bits, lru_position
    
    # Calculate which set and tag this address belongs to
    set_index = (address // BLOCK_SIZE) % NUM_SETS
    tag = address // BLOCK_SIZE
    
    # Search for the block in this set
    for way_number in range(ASSOC):
        is_valid = valid_bits[set_index][way_number]
        tag_matches = tag_array[set_index][way_number] == tag
        # Found the block - update LRU tracking
        if is_valid and tag_matches:
            # Make all blocks in this set older
            for other_way in range(ASSOC):
                lru_position[set_index][other_way] += 1
            
            # Mark this block as most recently used
            lru_position[set_index][way_number] = 0
            break

def update_fifo(address):
    pass

def find_block_to_replace(set_index):
    if REPLACEMENT_POLICY == 0:  # LRU
        # Find the way with the highest counter (least recently used)
        max_counter = -1
        replace_way = 0
        for way in range(ASSOC):
            if lru_position[set_index][way] > max_counter: 
                max_counter = lru_position[set_index][way]
                replace_way = way
        return replace_way
    
    else:  # FIFO
        replace_way = fifo_pointers[set_index]
        # Update pointer for next replacement
        fifo_pointers[set_index] = (fifo_pointers[set_index] + 1) % ASSOC
        return replace_way

def handle_write_operation(operation, set_index, way):
    global memory_writes_count, dirty
    
    if operation == 'W':
        if WRITE_POLICY == 0:  # Write-through 
            memory_writes_count += 1  # Immediate write to memory
            dirty[set_index][way] = False  # Block remains clean
        else:  # Write-back
            dirty[set_index][way] = True  # Mark as dirty

def handle_cache_miss(operation, set_index, tag):
    global Miss, memory_reads_count, memory_writes_count
    global tag_array, valid_bits, dirty, lru_position
    
    Miss += 1
    memory_reads_count += 1  # Always read from memory on miss
    
    # Find which block to replace
    way_to_replace = find_block_to_replace(set_index)
    
    # Write back if block is dirty and using write-back 
    if dirty[set_index][way_to_replace] and WRITE_POLICY == 1:
        memory_writes_count += 1
    
    # Replace the block with new data
    tag_array[set_index][way_to_replace] = tag
    valid_bits[set_index][way_to_replace] = True
    
    # Initialize dirty bit based on operation 
    if operation == 'W':
        if WRITE_POLICY == 0:  # Write-through
            dirty[set_index][way_to_replace] = False
        else:  # Write-back  
            dirty[set_index][way_to_replace] = True
    else:  # Read operation
        dirty[set_index][way_to_replace] = False  # Read blocks start clean
    
    # Update replacement policy tracking
    if REPLACEMENT_POLICY == 0:  # LRU
        for w in range(ASSOC):
            lru_position[set_index][w] += 1
        lru_position[set_index][way_to_replace] = 0

def simulate_access(op, address):
    global Hit, Miss, memory_writes_count
    
    # Calculate set index and tag 
    set_index = (address // BLOCK_SIZE) % NUM_SETS
    tag = address // BLOCK_SIZE

    # Check all ways in the set for a hit
    hit_found = False
    for i in range(ASSOC):
        if valid_bits[set_index][i] and tag_array[set_index][i] == tag:
            # Cache hit - update statistics
            Hit += 1
            hit_found = True
            
            # Handle write on hit
            handle_write_operation(op, set_index, i)
            
            # Update replacement policy
            if REPLACEMENT_POLICY == 0:  # LRU policy 
                update_lru(address)
            else:
                update_fifo(address)
            
            break  # Exit after finding hit
    
    # Handle cache miss if no hit found
    if not hit_found:
        # For write-through writes on miss, count the write here
        if op == 'W' and WRITE_POLICY == 0:
            memory_writes_count += 1
        handle_cache_miss(op, set_index, tag)

if __name__ == "__main__":
    # Setting up the argument parser 
    parser = argparse.ArgumentParser(description="Cache Simulation using Trace Files")

    # Adding arguments to include all required parameters
    parser.add_argument("cache_size", type=int, help="Cache size in bytes")
    parser.add_argument("assoc", type=int, help="Associativity")
    parser.add_argument("replacement", type=int, help="0=LRU, 1=FIFO")
    parser.add_argument("wb", type=int, help="0=write-through, 1=write-back")
    parser.add_argument("trace_file", type=str, help="Path to the trace file")

    # Parsing the command line arguments
    args = parser.parse_args()

    # Validate input arguments
    if args.cache_size <= 0 or args.assoc <= 0:
        print("Error: cache_size and assoc must be positive integers")
        sys.exit(1)
    
    if args.replacement not in [0, 1] or args.wb not in [0, 1]:
        print("Error: replacement and wb must be 0 or 1")
        sys.exit(1)

    # Configure the cache simulator
    cache_size = args.cache_size
    associativity = args.assoc
    replacement_policy = args.replacement
    write_policy = args.wb

    initialize_cache(cache_size, associativity, replacement_policy, write_policy)

    # Using the provided trace file path from the parsed arguments 
    try:
        with open(args.trace_file, 'r') as file:
            for line in file:
                op, address = line.split()
                address = int(address, 16)
                simulate_access(op, address)
    except FileNotFoundError:
        print(f"Error: Trace file '{args.trace_file}' not found")
        sys.exit(1)
    except Exception as e:
        print(f"Error reading trace file: {e}")
        sys.exit(1)

    # Calculate and display simulation results
    total_accesses = Hit + Miss
    if total_accesses > 0:
        miss_ratio = Miss / total_accesses
    else:
        miss_ratio = 0.0
    
    # Outputs
    print(f"{miss_ratio:.6f}")
    print(f"{float(memory_writes_count):.6f}")
    print(f"{float(memory_reads_count):.6f}")
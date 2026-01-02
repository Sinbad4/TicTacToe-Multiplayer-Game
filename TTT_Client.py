import socket
import re
import json 
import os

HOST = '127.0.0.1'  # Standard loopback IP address (localhost)
PORT = 5005  # Port to listen on (non-privileged ports are > 1023)
FORMAT = 'utf-8'
ADDR = (HOST, PORT)  # Creating a tuple of IP+PORT

def boardInterface(M,n, S,First):
    '''
    Prints the board interface with columns and rows  labels, and instructions if needed
    '''
    # Clear the screen (works on Unix-like systems; on Windows,use 'cls')
    os.system('clear')  # or 'cls' for Windows
    
    # Print a header 
    if(First): #if its before the first turn- print instructions
        print(f"Welcome! The Tic-Tac-Toe game is starting with {n-1} players. Your symbol is {S}")
        print("The moves notation is like chess. As you can see the rows are numberd with integers and the columns with letters.")
        print("If in your turn you want to put your symbol in some square, write 'column''row'")
        print("For example if its the bottom left square write 'a0' ")
    else: print("Your symbol is", S)
    print("")
    print("Tic-Tac-Toe Board")
    print("=================")
    
    print("   " + "----" * (n-1)+"---")   # Print row divider

    # Print the board with row numbers
    for i in range(n-1, -1, -1):  # Print from top row to bottom row
        row = M[i]
        formatted_row = [(cell) if cell != "" else " " for cell in row]
        print(f"{i}   " + " | ".join(formatted_row))  # Add row label
        print("   " +"---"+ "----" * (n-1))   # Print row divider

    # print columns  labels (a, b, c...)
    col_headers = "    " + "   ".join(chr(ord('a') + i) for i in range(n))
    print(col_headers)
    print("\n")

def find_available_games(av_games_str, num_players):
    """
    Gets an available games string (from the server) and the number of players
    return a list of available game IDs.
    example for input:
      "Available games:
       2 players: {game 1: 1 player waiting, game 3: 2 players waiting}
       3 players: {game 2: 1 player waiting}"
    """
    # Build a pattern for the desired number of players. The line should start with, for example, "2 players:"
    pattern = rf"^{num_players}\s+players:\s*\{{([^}}]+)\}}"
    match = re.search(pattern, av_games_str, re.MULTILINE)
    if not match: # no games available for that number of players
        return []  

    games_part = match.group(1)  #the part inside the braces
    game_ids = re.findall(r"game\s+(\d+):", games_part) # Find all occurrences of "game <id>:" in the string
    return game_ids #return list of game ids

def start_client():
    '''
    start to work- basically everything including connection with the server,
    pre game, game logic from the client side and post game
    '''

    print(client_socket.recv(1024).decode(FORMAT))  # wait for welcome message
    client_socket.send("I am ready to play".encode(FORMAT))# send ready status

    #receive available games and print them
    available_games = client_socket.recv(1024).decode(FORMAT)
    print(available_games)

    # Choose number of players(and make sure it's in the right range- 2 to 9)
    game_size = input("Enter the number of players you want the game to have (2 to 9): ")
    while not (game_size in ('2', '3', '4', '5', '6', '7', '8', '9')):
        game_size =  input("the number you entered isn't from 2 to 9, Enter again: ")
    #send the decision to the server and gets a confirmation
    client_socket.send(game_size.encode(FORMAT))
    msg= client_socket.recv(1024).decode(FORMAT)

    available_game_ids = find_available_games(available_games, game_size) #find the available games id

    # Choose a game or create a new one(and make sure the game the player chooses exists)
    game_choice = input("Enter game ID to join or 'new' to start a new game: ")
    while not ((game_choice in available_game_ids) or game_choice=="new"):
        game_choice = input("it's not a game id of an availble game or 'new', Enter again: ")
    #send the decision to the server and prints the final response from the server before the game starts
    client_socket.send(game_choice.encode(FORMAT))
    print(client_socket.recv(1024).decode())

    #the game starts

    #recieving the number of players, and the symbol from the server and sending a confirmation to the server
    data = client_socket.recv(1024).decode(FORMAT)
    client_socket.send("Data received.".encode(FORMAT))
    n, S = data.split(',') # Split the received data by comma
    First=True #the player is yet to do his first turn

    #iterate until a break when the game ends
    while(True):
        n=int(game_size)+1 #the board dimension

        # Receive and decode JSON string, sending confirmation to the server
        raw_data = client_socket.recv(4096).decode(FORMAT)
        client_socket.send("Data Received".encode(FORMAT))
        data = json.loads(raw_data)
        gameState, M, TurnS = data  # Unpack the data to game state, board and the current symbol turn

        boardInterface(M,n,S, First); #updating the board interface

        if(gameState==0): #if the game ended in a win
            if(TurnS==S):print("You won the game!") #if your turn was the last you won
            else: print(f"You lost the game :( ,the player with the symbol {TurnS} won!") #otherwise you lost
            break;
        if(gameState==1): #if the game ended in a draw
            print("the game ended in a draw")
            break;
        if(gameState==3): #if the game ended because one disconnection
            print("the game ended because one of the other players disconnected")
            break;
        
        #if its your turn now
        if(TurnS==S):
            #getting the move from the player and sending it to the server
            t = input("Its your turn, enter your next move ") 
            client_socket.send(t.encode(FORMAT)) 
            ErrorExist = client_socket.recv(1024).decode(FORMAT) # Receiving messege if Error exsits from server  
            #as long as there is an error getting another move and sending it to the server
            while (ErrorExist=='0'):
                 t = input("illegal Move, enter again a legal move")
                 client_socket.send(t.encode(FORMAT))  
                 ErrorExist = client_socket.recv(1024).decode(FORMAT) 
            #send final confirmation to server
            client_socket.send("Error data received".encode(FORMAT))
            First=False #the player has done his first turn
        #if its not your turn now   
        else:
            print("wait for your turn, its now the turn of",TurnS) 
    
    #after the game ended
    msg=client_socket.recv(1024).decode(FORMAT) #get the play again message
    #get an answer from the player (and make sure it's Y or N)
    again = input(msg)
    while (again !="Y" and again!='N'):
        again = input("illegal, enter Y for yes and N for no ")

    if(again=="Y"): #if the respones is yes
        client_socket.send('1'.encode(FORMAT)) #send the answer to the server
        start_client();  #start the client from the start
    else: #if the respones is no
        client_socket.send('0'.encode(FORMAT)) #send the answer to the server 
        print(client_socket.recv(1024).decode(FORMAT)) #gets disconnection confirmation
        client_socket.close()  # Closing client's connection with server 
        
# Main
if __name__ == "__main__":
    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM) # Opening client socket
    client_socket.connect((HOST, PORT))  # Connecting to server's socket

    print("[CLIENT] Started running")
    start_client() #starting client

    print("\nGoodbye client:)")

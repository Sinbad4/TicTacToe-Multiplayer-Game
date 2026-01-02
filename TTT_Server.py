import socket
import threading
import json

# Define constants
HOST = '127.0.0.1'  # Standard loopback IP address (localhost)
PORT = 5005  # Port to listen on (non-privileged ports are > 1023)
FORMAT = 'utf-8'  # Define the encoding format of messages from client-server
ADDR = (HOST, PORT)  # Creating a tuple of IP+PORT 


def isGameDone(M,n): 
    '''
    Gets M- 2 dimensional array nXn that represents the board
    returns the status of the game:
    0- a win
    1- a draw
    2- the game continues
    '''
    # checking rows
    for i in range(n):
       count=1;
       for j in range(1,n):
           if M[i][j] == M[i][j-1] and M[i][j]!='':
               count+=1
           else: 
               count=1;
           if count==3:
               return 0


   # checking columns
    for j in range(n):
       count=1;
       for i in range(1,n):
           if M[i][j] ==  M[i-1][j] and M[i][j]!='':
               count+=1
           else: 
               count=1;
           if count==3:
               return 0
    
   # checking right to left diagonals
    diagnal=[['', 0] for _ in range(2*n-1)];
    for i in range(n):
       for j in range(n):
           d=diagnal[i+j]
           if d[0]=='':
               d[0]=M[i][j]
               d[1]=1;
           elif M[i][j] ==d[0]:
               d[1]+=1
           else: 
               d[1]=1;
               d[0]=d[0]=M[i][j]
           if d[1]==3:
               return 0

   # checking left to right diagonals
   #diagonals 0 to n-1
    for k in range(n):
        s=""
        count=0;
        for i in range(k+1):
           j=n-k+i-1
           if(M[i][j]==s and M[i][j]!=''): 
               count+=1
           else: 
               count=1
               s=M[i][j]
           if count==3: 
              return 0
    #diagonals n to 2n-2 
    for k in range(n-1):
        s=""
        count=0;
        for i in range(k+1):
           j=n-k+i-1
           if(M[j][i]==s and M[j][i]!=''): 
               count+=1
           else: 
               count=1
               s=M[j][i]
           if count==3: 
              return 0
          
    #checking for draw
    for row in M:
        for s in row:
            if s == '':
                return 2
    #no win or empty space-draw
    return 1

def start_game(players, game_size, playersAddr):
    '''
    Start the Tic-Tac-Toe game
    game_size- number of players
    players- list of participating  players' sockets
    playersAddr- their corresponding addresses
    includes all the game logic from the server side
    '''

    n=game_size + 1  #the board dimension

    Symbols= ["X", "O", "<", ">", "E", "M", "H", "F", "P"] #list of available symbols
    Symbols= Symbols[:game_size] #minimize the list according to the game_size

    #send for each player the game size, and their symbol. waits for confirmation
    i=0;
    for conn in players:
        conn.send(f"{game_size},{Symbols[i]}".encode(FORMAT))
        conn.recv(1024).decode(FORMAT)
        i+=1

    #initiating variables
    M = [['' for _ in range(n)] for _ in range(n)] #2 dimensional array nXn that represents the board
    currentPlayeri=0;
    gameState=2; #the game continues
    TurnS= Symbols[0]

    #iterate until a break when the game ends
    while (True):
        disIndex=gamecleanUp(players, None, -1, 0,"hard") #find the index of a player that disconnected mid game(-1 if no one disconnected)
        if disIndex!=-1 and gameState==2:  #if a player disconnected and the game continues
            print(f"Client {playersAddr[disIndex]} disconnected abruptly")
            players[disIndex].close()  # Close the client's connection
            # Remove the player and his address
            del players[disIndex]  
            del playersAddr[disIndex]  
            game_size-=1
            gameState=3 #3- there is a player that disconnected

        TurnS=Symbols[currentPlayeri] #find this turn symbol

        #for each player send the gamestate, the board M, and this turn symbol. waits for confirmation
        for i in range(game_size):
            conn=players[i]
            conn.send(json.dumps([gameState, M, TurnS]).encode(FORMAT))
            conn.recv(1024).decode(FORMAT)
            if (i==currentPlayeri): #update the player's socekt that this is his turn 
                currentConn= conn

        if(gameState!=2): break; #if the game state isn't continue- break from the loop

        try:
            Move = currentConn.recv(1024).decode(FORMAT) #getting the move from the player that this is his turn
            #checks if the error exists and sending this information back to the player
            ErrorExist = is_valid_move(Move, n, M) 
            currentConn.send(ErrorExist.encode(FORMAT))
            #as long as there is an error get another move
            while ErrorExist == '0':
                Move = currentConn.recv(1024).decode(FORMAT)
                ErrorExist = is_valid_move(Move, n, M)
                currentConn.send(ErrorExist.encode(FORMAT))
            currentConn.recv(1024).decode(FORMAT) #get finalconfirmation from the player

            #seperate the move to letter, number and update the board accordingly
            letter = Move[0].upper() 
            number = int(Move[1:])
            letter_num = ord(letter) - ord('A')  #find the corresponding number to the letter 
            M[number][letter_num] = TurnS
        #if there is an error- the player disconnected during his turn    
        except (ConnectionResetError, BrokenPipeError) as e:
            print(f"Client {playersAddr[currentPlayeri]} disconnected abruptly: {e}")
            players[currentPlayeri].close()  # Close the client's connection
            # Remove the player and his address
            del players[currentPlayeri]
            del playersAddr[currentPlayeri] 
            game_size-=1
            gameState=3 #3- there is a player that disconnected
            continue #continue immediately to the next iteration for final update 

        gameState=isGameDone(M,n); #check the game state
        if(gameState==2): #if the game continue advance currentPlayeri and continue to the next player
            if(currentPlayeri==game_size-1): currentPlayeri=0; #if we got to the last player return to the first one
            else: currentPlayeri+=1
    
    return (game_size,players,playersAddr) #return the current case situation(in case a player disconnected)

def is_valid_move(Move, n, M):
    '''
    Get a move, the board M and its dimension n 
    return '0' if the move isn't valid (illegal or the square is occupied)
    return '1' if the move is valid
    '''

    # Check length constraints
    if len(Move) < 2:
        return '0'
    
    #seperate the move to letter, number
    letter = Move[0].upper() 
    number_str=Move[1:]
    
    # Validate the letter is within A to (A + n-1)
    max_letter = chr(ord('A') + n - 1)
    if not letter.isalpha() or letter > max_letter:
        return '0'
    
    # Validate the number is an integer between 1 and n
    try:
        number = int(number_str)
    except ValueError:
        return '0'
    if not (0 <= number <= n-1):
        return '0'  

    letter_num =ord(letter) - ord('A')  #find the corresponding number to the letter 
    #Validate the square is empty
    if(M[number][letter_num]!=''):
        return '0'

    return '1'


# Dictionary to hold waiting games for different player counts. the games stores players
waiting_queues = { 
    2: {}, 3: {}, 4: {}, 5: {}, 6: {}, 7: {}, 8: {}, 9: {}
}
# Dictionary to hold waiting games for different player counts. the games stores addresses
waiting_queuesAddr = { 
    2: {}, 3: {}, 4: {}, 5: {}, 6: {}, 7: {}, 8: {}, 9: {}
}
game_id_counter = 1  # Unique game ID counter

def handle_client(conn, addr):
    '''
    Get a client and his address.
    handle the pre game(choosing players number, choosing a game and so on)
    and the post game(another game, disconnection...)
    '''
    global game_id_counter

    #send a welcome message to the player and get confirmation
    conn.send("Welcome!".encode())
    msg = conn.recv(1024).decode()

    TotalCleanUp("soft")  # Clean up disconnected players before proceeding

    # find the Send available games
    available_games_str = "Available games:\n"
    for num_players, games in waiting_queues.items(): 
        if games: #for all the games that exists
            #construct a suitable string. example:
            # Available games:
            # 2 players: {game 1: 1 player waiting, game 3: 2 players waiting}
            # 3 players: {game 2: 1 player waiting}"
            game_details = ", ".join([f"game {gid}: {len(players)} player{'s' if len(players) > 1 else ''} waiting" for gid, players in games.items()])
            available_games_str += f"{num_players} players: {{{game_details}}}\n"

    conn.send(available_games_str.encode(FORMAT)) # Send the Send available games

    #get from the player the number of players and send confirmation
    num_players = int(conn.recv(1024).decode().strip()) 
    conn.send('num recieved'.encode(FORMAT))

    #renaming
    games_list = waiting_queues[num_players]
    games_listAddr= waiting_queuesAddr[num_players]


    choice = conn.recv(1024).decode().strip() #get the player choice for game
    #if the player wants a new game- create one
    if choice.lower() == "new":
        #pick a game id
        game_id = game_id_counter
        game_id_counter += 1
        #add the player and his address to new game
        waiting_queues[num_players][game_id] = [conn]
        waiting_queuesAddr[num_players][game_id] = [addr]
        #send a message to the player that he created a game
        conn.send(f"New {num_players}-player game created with ID {game_id}. Waiting for more players...".encode())
    #the player join an existing game
    else:
        game_id = int(choice) #the player's choice
         #add the player and his address to the game
        games_list[game_id].append(conn)
        games_listAddr[game_id].append(addr)
         #send a message to the player that he joined a game
        conn.send(f"Joined game {game_id}. Waiting for other players...".encode())
        #if there are enough players to start a game, start it
        if len(games_list[game_id]) == num_players:
            #take the players that will participate in the game(and their addresses)
            players=games_list[game_id]
            playersAddr=games_listAddr[game_id] 
            # remove the game from the waiting queues
            del waiting_queues[num_players][game_id]  
            del waiting_queuesAddr[num_players][game_id] 
            #start the game
            num_players,players,playersAddr = start_game(players, num_players, playersAddr)

            #after game ended

            #Broadcast the play again message to everyone first:
            for player in players:
                player.send("Want to play another game? Enter Y for yes and N for no".encode(FORMAT))

            # Now, for each player, start a thread that waits for the response
            for i in range(num_players):
                threading.Thread(target=play_again_thread, args=(players[i], playersAddr[i]), daemon=True).start()        


def TotalCleanUp(State):
    '''
    Clean up disconnected players from the waiting queues
    Using the function gamecleanUp(the State input is for that)
    '''
    for i in range(2, 10):  # Loop over the number of players
        if i in waiting_queues: #if there are games with the amount of players
            games_list = waiting_queues[i]
            for game_id in list(games_list.keys()):  # Loop over the games
                players = games_list[game_id]
                addr_list = waiting_queuesAddr[i][game_id]
                gamecleanUp(players, addr_list, game_id, i, State)  #start a game cleanup for the specific game


def gamecleanUp(players, addr_list, game_id, i,State):
    '''
    Getting State:
    if State="soft" delete the disconnected player from the file 
    if State="hard" return the disconnecting player index
    the rest of the inputs are properties of the game(players, their addresses, game id, i- place in waiting queue)
    '''
    for index in range(len(players) - 1, -1, -1):  # Iterate over the players in reverse 
        player = players[index]
        #its forbidden to use non-standard libraries for socket programming but I used
        #select here only to check if socket is readable- not for anything else(and not for communication with the client)
        import select
        readable, _, _ = select.select([player], [], [], 0) # Use select.select() to check if the socket is readable (non-blocking)

        if readable:  # If there's data to read
            try:
                data = player.recv(1024, socket.MSG_PEEK)
                if not data:  # Empty recv -> disconnected properly
                    raise ConnectionResetError
            # the socket disconnected abruptly
            except (socket.error, ConnectionResetError):
                #if State="soft" delete the disconnected player from the file 
                if State=="soft":
                     # Store before removing and printing a message
                    games_list = waiting_queues[i]
                    disconnected_addr = addr_list[index] 
                    print(f"Player at {disconnected_addr} disconnected.")
                    # Remove the disconnected player and printing a message
                    del players[index]
                    del addr_list[index]
                    print(f"Removed player {disconnected_addr} from game {game_id}.")

                    # If the game queue is now empty, remove it completely
                    if len(players) == 0:
                        del games_list[game_id]
                        del waiting_queuesAddr[i][game_id]
                #else return the disconnecting player index
                else:
                    return index
        else:
            pass # If select.select() says it's not readable, the connection is still fine
    return -1


def play_again_thread(player, addr):
    '''
    The function gets a player and his address, and waits for his response if he wants to play again
    if yes- starting handle_client(player, addr) again,otherwise the player disconnects
    '''
    # get from the player a respone if he want to play again
    response = player.recv(1024).decode(FORMAT).strip()
    if response == '1': #if the respones is yes
        print(f"Player at {addr} wants to play again.")
        handle_client(player, addr) #start again handle_client(player, addr)
    else: #if the respones is no
        #the player disconnects
        print(f"Player at {addr} does not want to play again.")
        player.send("Thanks for playing, disconnecting.".encode(FORMAT))
        player.close()

def startServer():
    '''
    listening for clients, and opening an handle_client thread for each one that accepted
    '''
    server_socket.bind(ADDR)  # binding socket with specified IP+PORT tuple
    server_socket.listen()  # Server is open for connections
    print("[SERVER] Waiting for connections...")
    while True:
        conn, addr = server_socket.accept() #accept connection
        print(f"[NEW CONNECTION] {addr} connected.") 
        threading.Thread(target=handle_client, args=(conn, addr)).start() #opening an handle_client thread for each one that accepted


# Main
if __name__ == '__main__':
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)  # Opening Server socket

    print("[STARTING] server is starting...")
    startServer() #start server

    print("THE END!")

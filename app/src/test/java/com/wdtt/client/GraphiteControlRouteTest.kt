package com.wdtt.client
import java.net.InetAddress
import java.net.ServerSocket
import org.junit.Assert.*
import org.junit.Test
class GraphiteControlRouteTest {
 @Test fun createsUnconnectedSocket(){GraphiteControlRoute.socketFactory.createSocket().use{assertFalse(it.isConnected)}}
 @Test fun connectsToRequestedHostAndPort(){
  val loopback=InetAddress.getByName("127.0.0.1")
  ServerSocket(0,1,loopback).use{server->
   GraphiteControlRoute.socketFactory.createSocket("127.0.0.1",server.localPort).use{client->
    assertEquals(loopback,client.inetAddress);assertEquals(server.localPort,client.port)
   }
  }
 }
 @Test fun preservesExplicitLocalBinding(){
  val loopback=InetAddress.getByName("127.0.0.1")
  ServerSocket(0,1,loopback).use{server->
   GraphiteControlRoute.socketFactory.createSocket(loopback,server.localPort,loopback,0).use{client->
    assertEquals(loopback,client.localAddress);assertEquals(server.localPort,client.port)
   }
  }
 }
}
